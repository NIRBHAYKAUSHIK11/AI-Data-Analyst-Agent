"""Builds a compact schema context for LLM prompts.

The context is intentionally small and human-readable because the LLM
needs to fit it into its prompt. We include table names, column names,
types, primary keys, and a few sample rows so the SQL Generation Agent
has enough signal to write correct queries.
"""
from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from app.services.connection_manager import ConnectionManager


class SchemaService:
    async def describe(self, dataset_key: str, sample_rows: int = 3) -> Dict[str, Any]:
        schema = await ConnectionManager.introspect(dataset_key)

        # Pull a few sample rows from each table to help the LLM.
        for table in schema.get("tables", []):
            try:
                rows = await ConnectionManager.execute(
                    dataset_key,
                    f'SELECT * FROM "{table["name"]}" LIMIT {int(sample_rows)}',
                )
                table["sample_rows"] = rows
            except Exception:
                table["sample_rows"] = []

        return schema

    def to_prompt(self, schema: Dict[str, Any], max_tables: Optional[int] = None) -> str:
        """Render the schema as a compact string for the LLM prompt."""
        tables: List[Dict[str, Any]] = schema.get("tables", [])
        if max_tables:
            tables = tables[:max_tables]

        lines: List[str] = ["# DATABASE SCHEMA", ""]
        for t in tables:
            lines.append(f"## Table: {t['name']}")
            cols = ", ".join(
                f"{c['name']} ({c['type']}{' PK' if c.get('pk') else ''}{', nullable' if c.get('nullable') else ', not null'})"
                for c in t["columns"]
            )
            lines.append(f"Columns: {cols}")
            if t.get("foreign_keys"):
                fk_lines = [
                    f"  - {fk.get('constrained_columns')} -> {fk.get('referred_table')}.{fk.get('referred_columns')}"
                    for fk in t["foreign_keys"]
                    if fk.get("constrained_columns")
                ]
                if fk_lines:
                    lines.append("Foreign keys:")
                    lines.extend(fk_lines)
            sample = t.get("sample_rows") or []
            if sample:
                lines.append("Sample rows:")
                for r in sample[:2]:
                    lines.append(f"  {json.dumps(r, default=str)[:200]}")
            lines.append("")
        return "\n".join(lines)
