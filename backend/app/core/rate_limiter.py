"""Redis-backed sliding window rate limiter.

Fail-open: if Redis is unreachable we allow the request through so the
platform stays available during cache outages. Logged loudly via structlog.
"""
from __future__ import annotations

import time
from typing import Optional

import redis.asyncio as redis_async
import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)


class RateLimiter:
    """Sliding-window counter per `key`."""

    def __init__(self, client: Optional[redis_async.Redis] = None) -> None:
        self.client = client

    async def _get_client(self) -> Optional[redis_async.Redis]:
        if self.client is None:
            try:
                self.client = redis_async.from_url(
                    settings.redis_url, decode_responses=True
                )
                # Probe the connection once so we fail fast in `hit`.
                await self.client.ping()
            except Exception as exc:  # pragma: no cover
                logger.warning("ratelimit.redis_unavailable", error=str(exc))
                self.client = None
        return self.client

    async def ping(self) -> bool:
        """Return True if Redis is reachable, False otherwise.

        Used by readiness probes. Never raises — the rate limiter is fail-open
        by design and we don't want a transient outage to 5xx the probe.
        """
        try:
            client = await self._get_client()
            if client is None:
                return False
            await client.ping()
            return True
        except Exception as exc:
            logger.warning("ratelimit.ping_failed", error=str(exc))
            return False

    async def hit(self, key: str, limit: int, window_s: int) -> bool:
        """Return True if the request is within the limit."""
        client = await self._get_client()
        if client is None:
            return True  # fail open

        bucket = int(time.time() // window_s)
        redis_key = f"rl:{key}:{bucket}"
        try:
            count = await client.incr(redis_key)
            if count == 1:
                await client.expire(redis_key, window_s)
            return count <= limit
        except Exception as exc:  # pragma: no cover
            logger.warning("ratelimit.degraded", error=str(exc))
            return True

    async def close(self) -> None:
        if self.client is not None:
            try:
                await self.client.close()
            except Exception:  # pragma: no cover
                pass
            self.client = None
