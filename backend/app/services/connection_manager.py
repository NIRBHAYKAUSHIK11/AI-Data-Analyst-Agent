"""Unified connection manager for PostgreSQL, MySQL, SQLite, SQL Server.

A connection is identified by a stable `key` (e.g. ``demo_ecommerce``) and holds
an async SQLAlchemy engine plus cached schema metadata.

The manager also boots in-memory SQLite engines for the demo datasets
(ecommerce, sales, marketing, finance, customer) so the platform works
out-of-the-box with zero external database configuration.
"""
from __future__ import annotations

import asyncio
import os
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import structlog
from sqlalchemy import inspect, text
from sqlalchemy.engine import URL
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.core.config import settings

logger = structlog.get_logger(__name__)


# --------------------------------------------------------------------- helpers
def _build_url(kind: str, raw: str) -> str:
    """Coerce a user-provided URL into a SQLAlchemy async URL."""
    raw = raw.strip()
    if kind == "postgres":
        return raw.replace("postgresql://", "postgresql+asyncpg://", 1) if raw.startswith(
            "postgresql://"
        ) else raw
    if kind == "mysql":
        return raw.replace("mysql://", "mysql+aiomysql://", 1) if raw.startswith("mysql://") else raw
    if kind == "sqlserver":
        return raw.replace("mssql://", "mssql+aioodbc://", 1) if raw.startswith("mssql://") else raw
    return raw  # sqlite


# ------------------------------------------------------------------- registry
@dataclass
class ConnectionInfo:
    key: str
    kind: str
    description: str
    engine: AsyncEngine
    is_demo: bool = False
    schema: Dict[str, Any] = field(default_factory=dict)


class ConnectionManager:
    """In-memory registry of live connections."""

    _registry: Dict[str, ConnectionInfo] = {}
    _lock = asyncio.Lock()

    # ----- public api --------------------------------------------------
    @classmethod
    async def bootstrap_demo(cls) -> None:
        """Async bootstrap of demo datasets. Safe to call repeatedly."""
        from app.services.demo_data import bootstrap_all_demos

        await bootstrap_all_demos()

    @classmethod
    async def register(
        cls,
        key: str,
        kind: str,
        connection_url: str,
        description: str = "",
        is_demo: bool = False,
    ) -> ConnectionInfo:
        async with cls._lock:
            if key in cls._registry:
                return cls._registry[key]
            url = _build_url(kind, connection_url)
            engine = create_async_engine(url, pool_pre_ping=True, future=True)
            info = ConnectionInfo(
                key=key,
                kind=kind,
                description=description,
                engine=engine,
                is_demo=is_demo,
            )
            cls._registry[key] = info
            logger.info("connection.registered", key=key, kind=kind, is_demo=is_demo)
            return info

    @classmethod
    def get(cls, key: str) -> ConnectionInfo:
        if key not in cls._registry:
            raise KeyError(f"Unknown connection key: {key}")
        return cls._registry[key]

    @classmethod
    def list(cls) -> List[ConnectionInfo]:
        return list(cls._registry.values())

    @classmethod
    async def dispose_all(cls) -> None:
        for info in cls._registry.values():
            try:
                if info.engine is not None:
                    await info.engine.dispose()
            except Exception:  # pragma: no cover
                pass
        cls._registry.clear()

    # ----- schema helpers ---------------------------------------------
    @classmethod
    async def introspect(cls, key: str) -> Dict[str, Any]:
        info = cls.get(key)
        if info.schema:
            return info.schema
        schema: Dict[str, Any] = {"tables": []}
        async with info.engine.connect() as conn:
            def _reflect(sync_conn):  # noqa: ANN001
                insp = inspect(sync_conn)
                tables = []
                for table_name in insp.get_table_names():
                    cols = [
                        {
                            "name": c["name"],
                            "type": str(c["type"]),
                            "nullable": c.get("nullable", True),
                            "pk": c.get("primary_key", False),
                        }
                        for c in insp.get_columns(table_name)
                    ]
                    fks = [
                        {
                            "constrained_columns": fk.get("constrained_columns"),
                            "referred_table": fk.get("referred_table"),
                            "referred_columns": fk.get("referred_columns"),
                        }
                        for fk in insp.get_foreign_keys(table_name)
                    ]
                    tables.append({"name": table_name, "columns": cols, "foreign_keys": fks})
                return tables

            tables = await conn.run_sync(_reflect)
        schema["tables"] = tables
        info.schema = schema
        return schema

    @classmethod
    async def execute(cls, key: str, sql: str, params: Optional[dict] = None) -> List[Dict[str, Any]]:
        info = cls.get(key)
        async with info.engine.connect() as conn:
            stmt = text(sql)
            result = await conn.execute(stmt, params or {})
            if not result.returns_rows:
                return []
            columns = list(result.keys())
            return [dict(zip(columns, row)) for row in result.fetchall()]


def is_asyncpg_dialect(kind: str) -> bool:
    return kind in {"postgres", "demo"}
