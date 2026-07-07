"""Safe query execution with timeouts and Redis-backed result caching."""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import structlog

from app.core.config import settings
from app.observability.metrics import QUERIES_TOTAL, QUERY_LATENCY
from app.services.cache import ResultCache
from app.services.connection_manager import ConnectionManager
from app.services.sql_validator import ValidationResult

logger = structlog.get_logger(__name__)


@dataclass
class QueryResult:
    columns: List[str]
    rows: List[List[Any]]
    row_count: int
    duration_ms: int
    truncated: bool = False
    cached: bool = False
    explain: Optional[Dict[str, Any]] = None


class QueryExecutor:
    """Executes validated SQL against the connection manager with a hard timeout."""

    def __init__(self, cache: Optional[ResultCache] = None) -> None:
        self.cache = cache

    async def _cache(self) -> Optional[ResultCache]:
        return self.cache

    async def run(
        self,
        dataset_key: str,
        validation: ValidationResult,
        use_cache: bool = True,
    ) -> QueryResult:
        info = ConnectionManager.get(dataset_key)

        if use_cache:
            cache = await self._cache()
            if cache is not None:
                hit = await cache.get(dataset_key, validation.sql)
                if hit is not None:
                    return QueryResult(
                        columns=hit.get("columns", []),
                        rows=hit.get("rows", []),
                        row_count=int(hit.get("row_count", 0)),
                        duration_ms=int(hit.get("duration_ms", 0)),
                        truncated=bool(hit.get("truncated", False)),
                        cached=True,
                    )

        start = time.perf_counter()
        try:
            with QUERY_LATENCY.time():
                rows_dicts = await asyncio.wait_for(
                    ConnectionManager.execute(dataset_key, validation.sql),
                    timeout=settings.sql_statement_timeout_s,
                )
        except asyncio.TimeoutError as exc:
            QUERIES_TOTAL.labels(status="timeout").inc()
            logger.warning("query.timeout", dataset=dataset_key)
            raise TimeoutError(
                f"Query exceeded {settings.sql_statement_timeout_s}s timeout"
            ) from exc
        except Exception as exc:
            QUERIES_TOTAL.labels(status="error").inc()
            logger.exception("query.error", dataset=dataset_key, error=str(exc))
            raise

        truncated = len(rows_dicts) > settings.sql_max_rows
        if truncated:
            rows_dicts = rows_dicts[: settings.sql_max_rows]

        columns = list(rows_dicts[0].keys()) if rows_dicts else []
        rows_as_lists = [list(r.values()) for r in rows_dicts]
        duration_ms = int((time.perf_counter() - start) * 1000)

        result = QueryResult(
            columns=columns,
            rows=rows_as_lists,
            row_count=len(rows_as_lists),
            duration_ms=duration_ms,
            truncated=truncated,
            cached=False,
        )

        if use_cache:
            cache = await self._cache()
            if cache is not None:
                await cache.set(
                    dataset_key,
                    validation.sql,
                    {
                        "columns": result.columns,
                        "rows": result.rows,
                        "row_count": result.row_count,
                        "duration_ms": result.duration_ms,
                        "truncated": result.truncated,
                    },
                )

        QUERIES_TOTAL.labels(status="ok").inc()
        return result
