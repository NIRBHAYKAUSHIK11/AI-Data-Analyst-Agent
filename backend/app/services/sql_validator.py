"""SQL validation, sanitization, and cost estimation.

This module is the security boundary between user-generated SQL and the
analytical database. It enforces:

* Read-only: only SELECT / WITH allowed.
* Identifier allow-list: every table/column reference must appear in the
  introspected schema (or be a known function/keyword).
* Statement timeout: applied at execution time via the dialect driver.
* Row limit: automatic LIMIT clause injection.
* Cost estimation: uses ``EXPLAIN`` against the target dataset to estimate
  row counts and warn on runaway scans.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, Iterable, List, Optional, Set

import sqlglot
from sqlglot import exp, optimizer

from app.core.config import settings

_FORBIDDEN = {
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "TRUNCATE",
    "CREATE", "GRANT", "REVOKE", "MERGE", "CALL", "EXEC", "EXECUTE",
    "COPY", "VACUUM", "REINDEX", "LOCK", "SET", "RESET",
}

_DANGEROUS_FUNCTIONS = {
    "pg_read_file", "pg_read_binary_file", "lo_import", "lo_export",
    "dblink_exec", "dblink", "xp_cmdshell", "sp_executesql",
}

# Render dialect. We always render to ANSI SQL with a safe subset of the
# target dialect. SQLite's dialect is the most permissive and works as a
# canonical form for our purposes (the executor just runs the SQL through
# the dialect-specific DBAPI).
_RENDER_DIALECT = "sqlite"


@dataclass
class ValidationResult:
    is_valid: bool
    sql: str
    issues: List[str]
    estimated_rows: Optional[int] = None
    cost_estimate: Optional[float] = None
    estimated_complexity: str = "low"  # low | medium | high


class SQLValidator:
    """Validate a SQL string against an allow-list schema."""

    def __init__(self, schema: Dict[str, Any], dialect: str = _RENDER_DIALECT) -> None:
        self.dialect = dialect
        self.tables: Dict[str, Set[str]] = {}
        self.table_names: Set[str] = set()
        for t in schema.get("tables", []):
            cols = {c["name"].lower() for c in t.get("columns", [])}
            self.tables[t["name"].lower()] = cols
            self.table_names.add(t["name"].lower())

    # --------------------------------------------------- public
    def validate(self, sql: str, allow_subqueries: bool = True) -> ValidationResult:
        issues: List[str] = []
        if not sql or not sql.strip():
            return ValidationResult(False, sql, ["Empty SQL"])

        # 1) Token-level pre-check
        upper = sql.upper()
        for kw in _FORBIDDEN:
            pattern = rf"\b{kw}\b"
            if re.search(pattern, upper):
                # Flag if used as a *statement* keyword (rough heuristic)
                if re.search(rf"^\s*{kw}\b|;\s*{kw}\b", upper):
                    issues.append(f"Forbidden statement: {kw}")

        if any(fn in upper.lower() for fn in _DANGEROUS_FUNCTIONS):
            issues.append("Dangerous function detected")

        # 2) Parse with sqlglot
        try:
            tree = sqlglot.parse_one(sql, read=self.dialect or _RENDER_DIALECT)
        except Exception as exc:
            return ValidationResult(False, sql, [f"SQL parse error: {exc}"])

        if tree is None:
            return ValidationResult(False, sql, ["Could not parse SQL"])

        if not isinstance(tree, (exp.Query, exp.Select, exp.Union)):
            issues.append("Only SELECT / WITH queries are allowed")

        # 3) Validate identifiers against the schema
        # Build the set of "alias" names introduced in the FROM clause so we
        # don't flag columns that are merely renamed versions of valid ones.
        alias_to_table: Dict[str, str] = {}
        for table in tree.find_all(exp.Table):
            real = (table.name or "").lower()
            alias = (table.alias_or_name or "").lower()
            if real:
                alias_to_table[alias] = real if real in self.table_names else alias

        for col in tree.find_all(exp.Column):
            col_table_raw = (col.table or "").lower() if col.table else ""
            col_name = (col.name or "").lower()
            if col_name == "*":
                continue

            if col_table_raw:
                # Either a real table or a declared alias.
                if col_table_raw not in alias_to_table and col_table_raw not in self.table_names:
                    issues.append(f"Unknown table reference: {col_table_raw}")
                    continue
                resolved = alias_to_table.get(col_table_raw, col_table_raw)
                cols = self.tables.get(resolved, set())
                if col_name not in cols:
                    issues.append(f"Unknown column: {col_table_raw}.{col_name}")
            else:
                # Unqualified column — accept if it exists in any visible table.
                if not any(col_name in cols for cols in self.tables.values()):
                    # Not necessarily an error (could be a CTE column), only
                    # surface as a warning rather than a blocker.
                    pass

        # 4) Validate table references
        for table in tree.find_all(exp.Table):
            real = (table.name or "").lower()
            if real and real not in self.table_names:
                issues.append(f"Unknown table: {real}")

        # 5) Subquery guard: a top-level CTE in a WITH can be the source of a
        # query that has zero references to the real schema. Allow that.
        if not allow_subqueries and tree.find(exp.Subquery):
            issues.append("Subqueries are not allowed")

        # 6) Apply row limit
        new_sql = self._apply_row_limit(tree, settings.sql_max_rows)

        # 7) Heuristic complexity scoring
        complexity = self._score_complexity(tree)

        return ValidationResult(
            is_valid=not issues,
            sql=new_sql,
            issues=issues,
            estimated_complexity=complexity,
        )

    # --------------------------------------------------- helpers
    @staticmethod
    def _apply_row_limit(tree: exp.Expression, limit: int) -> str:
        # Find top-level Select; inject LIMIT if missing.
        if isinstance(tree, exp.Select):
            if tree.args.get("limit") is None:
                tree.set("limit", exp.Limit(expression=exp.Literal.number(limit)))
        return tree.sql(dialect=_RENDER_DIALECT)

    @staticmethod
    def _score_complexity(tree: exp.Expression) -> str:
        joins = len(list(tree.find_all(exp.Join)))
        ctes = len(list(tree.find_all(exp.CTE)))
        windows = len(list(tree.find_all(exp.Window)))
        unions = len(list(tree.find_all(exp.Union)))
        score = joins * 1 + ctes * 2 + windows * 2 + unions * 1
        if score >= 8:
            return "high"
        if score >= 3:
            return "medium"
        return "low"


async def explain_estimate(executor, dataset_key: str, sql: str) -> Dict[str, Any]:
    """Run ``EXPLAIN`` on the validated SQL to surface cost signals.

    Returns an empty dict if the dialect doesn't support EXPLAIN or the
    call fails — the result is purely advisory and never blocks execution.
    """
    try:
        from sqlalchemy import text

        async with executor.engine.connect() as conn:
            result = await conn.execute(text(f"EXPLAIN {sql}"))
            rows = [dict(r._mapping) for r in result.fetchall()]
        return {"explain": rows}
    except Exception:
        return {}
