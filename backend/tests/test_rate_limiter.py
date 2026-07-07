"""Tests for the Redis-backed rate limiter (Phase 3)."""
from __future__ import annotations

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from app.core.rate_limiter import RateLimiter


class _FakeRedis:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.counts: dict[str, int] = {}

    async def incr(self, key: str) -> int:
        if self.fail:
            raise RedisConnectionError("simulated outage")
        self.counts[key] = self.counts.get(key, 0) + 1
        return self.counts[key]

    async def expire(self, key: str, ttl: int) -> bool:
        return True

    async def ping(self) -> bool:
        if self.fail:
            raise RedisConnectionError("simulated outage")
        return True

    async def close(self) -> None:
        pass


@pytest.mark.asyncio
async def test_limiter_allows_under_limit():
    fake = _FakeRedis()
    rl = RateLimiter(client=fake)  # type: ignore[arg-type]
    for _ in range(5):
        ok = await rl.hit("user:a", limit=10, window_s=60)
        assert ok is True


@pytest.mark.asyncio
async def test_limiter_rejects_over_limit():
    fake = _FakeRedis()
    rl = RateLimiter(client=fake)  # type: ignore[arg-type]
    for _ in range(3):
        assert await rl.hit("user:b", limit=3, window_s=60) is True
    # 4th call should fail
    assert await rl.hit("user:b", limit=3, window_s=60) is False


@pytest.mark.asyncio
async def test_limiter_fails_open_when_redis_down():
    fake = _FakeRedis(fail=True)
    rl = RateLimiter(client=fake)  # type: ignore[arg-type]
    # Should not raise and should allow the request
    assert await rl.hit("user:c", limit=1, window_s=60) is True
