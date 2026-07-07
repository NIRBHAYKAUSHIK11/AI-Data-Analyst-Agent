"""Redis-backed result cache.

Used by the SQL execution path to short-circuit identical queries for a
short window. The cache key is a SHA-256 of ``(dataset_key, sql)`` — the
parameters would normally be part of the key but the validator already
prevents parameter binding for user-supplied queries.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import time
from typing import Any, Optional

import redis.asyncio as redis_async
import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)


class ResultCache:
    """Tiny wrapper over redis with JSON encoding."""

    def __init__(self, ttl_s: int = 60, client: Optional[redis_async.Redis] = None) -> None:
        self.ttl_s = ttl_s
        self.client = client

    async def _get_client(self) -> Optional[redis_async.Redis]:
        if self.client is None:
            try:
                self.client = redis_async.from_url(settings.redis_url, decode_responses=True)
                await self.client.ping()
            except Exception as exc:  # pragma: no cover
                logger.warning("cache.redis_unavailable", error=str(exc))
                self.client = None
        return self.client

    async def ping(self) -> bool:
        """Return True if Redis is reachable. Never raises."""
        try:
            client = await self._get_client()
            if client is None:
                return False
            await client.ping()
            return True
        except Exception as exc:
            logger.warning("cache.ping_failed", error=str(exc))
            return False

    @staticmethod
    def fingerprint(dataset_key: str, sql: str) -> str:
        h = hashlib.sha256(f"{dataset_key}|{sql}".encode("utf-8"))
        return h.hexdigest()

    async def get(self, dataset_key: str, sql: str) -> Optional[dict[str, Any]]:
        client = await self._get_client()
        if client is None:
            return None
        key = f"qc:{self.fingerprint(dataset_key, sql)}"
        try:
            raw = await client.get(key)
        except Exception:
            return None
        if not raw:
            return None
        try:
            payload = json.loads(raw)
            payload["__cached_at"] = payload.get("__cached_at", time.time())
            return payload
        except Exception:
            return None

    async def set(self, dataset_key: str, sql: str, value: dict[str, Any]) -> None:
        client = await self._get_client()
        if client is None:
            return
        key = f"qc:{self.fingerprint(dataset_key, sql)}"
        value = {**value, "__cached_at": time.time()}
        try:
            await client.set(key, json.dumps(value, default=str), ex=self.ttl_s)
        except Exception as exc:  # pragma: no cover
            logger.warning("cache.set_failed", error=str(exc))

    async def close(self) -> None:
        if self.client is not None:
            try:
                await self.client.close()
            except Exception:  # pragma: no cover
                pass
            self.client = None