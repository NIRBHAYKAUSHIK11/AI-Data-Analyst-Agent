"""Generate SQL from natural language using the LLM.

The generator is *schema-aware* — it receives the discovered schema in the
system prompt — and *self-correcting* — it retries once if the validator
rejects the query.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import structlog

from app.services.llm_client import LLMClient
from app.services.sql_validator import SQLValidator, ValidationResult

logger = structlog.get_logger(__name__)


@dataclass
class GenerationResult:
    question: str
    sql: str
    reasoning: str
    validation: ValidationResult
    attempts: int


_SQL_BLOCK = re.compile(r"```sql\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def _extract_sql(text: str) -> str:
    """Pull the SQL out of an LLM response (fenced block or bare statement)."""
    match = _SQL_BLOCK.search(text)
    if match:
        return match.group(1).strip()
    # Heuristic: first line that looks like a statement
    for line in text.splitlines():
        s = line.strip().rstrip(";")
        if s.lower().startswith(("select", "with")):
            return s
    return text.strip()


class SQLGenerator:
    SYSTEM_PROMPT = """You are an expert data analyst that writes safe, optimized SQL.

Rules:
- Read-only queries only. No INSERT, UPDATE, DELETE, DROP, etc.
- Use the exact table and column names from the provided schema.
- Prefer ANSI SQL that works in PostgreSQL, MySQL, SQLite, and SQL Server.
- Use CTEs when they improve readability.
- Apply a sensible LIMIT (the platform adds a safety cap automatically).
- Always return your SQL inside a single ```sql ... ``` fenced block.
- Add a one-paragraph "reasoning" before the code block explaining your approach.
- If the question is ambiguous, make the most business-reasonable assumption
  and state it explicitly in the reasoning.
"""

    def __init__(self, llm: Optional[LLMClient] = None) -> None:
        self.llm = llm or LLMClient()

    async def generate(
        self,
        question: str,
        schema_prompt: str,
        validator: SQLValidator,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> GenerationResult:
        history = history or []
        messages: List[Dict[str, str]] = [
            {"role": "system", "content": self.SYSTEM_PROMPT},
            {"role": "user", "content": f"### SCHEMA\n{schema_prompt}\n\n### QUESTION\n{question}"},
            *history,
        ]
        attempts = 0
        last_validation: Optional[ValidationResult] = None
        last_response_text: str = ""

        for attempt in range(1, 3):
            attempts = attempt
            response = await self.llm.chat(messages, temperature=0.0)
            last_response_text = response.text
            sql = _extract_sql(response.text)
            last_validation = validator.validate(sql)
            if last_validation.is_valid:
                return GenerationResult(
                    question=question,
                    sql=last_validation.sql,
                    reasoning=self._extract_reasoning(response.text),
                    validation=last_validation,
                    attempts=attempts,
                )
            # Feed back the issue to the LLM for a retry
            messages.append({"role": "assistant", "content": response.text})
            messages.append(
                {
                    "role": "user",
                    "content": (
                        "Your previous SQL failed validation with these issues:\n"
                        + "\n".join(f"- {i}" for i in last_validation.issues)
                        + "\n\nPlease rewrite the SQL to fix them."
                    ),
                }
            )
            logger.info("sql.gen.retry", attempt=attempt, issues=last_validation.issues)

        # After 2 attempts, return the last attempt with issues attached.
        assert last_validation is not None
        return GenerationResult(
            question=question,
            sql=last_validation.sql,
            reasoning=self._extract_reasoning(last_response_text),
            validation=last_validation,
            attempts=attempts,
        )

    @staticmethod
    def _extract_reasoning(text: str) -> str:
        if "```" not in text:
            return text.strip()
        return text.split("```", 1)[0].strip()
