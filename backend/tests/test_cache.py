"""Tests for the result cache (Phase 3)."""
from __future__ import annotations

from typing import Any, Optional

import pytest

from app.services.cache import ResultCache


class _FakeRedis:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.store: dict[str, str] = {}

    async def get(self, key: str) -> Optional[str]:
        if self.fail:
            raise ConnectionError("simulated outage")
        return self.store.get(key)

    async def set(self, key: str, value: str, ex: int = 0) -> bool:
        if self.fail:
            raise ConnectionError("simulated outage")
        self.store[key] = value
        return True

    async def ping(self) -> bool:
        if self.fail:
            raise ConnectionError("simulated outage")
        return True

    async def close(self) -> None:
        pass


@pytest.mark.asyncio
async def test_fingerprint_is_stable_and_unique():
    a = ResultCache.fingerprint("demo", "SELECT 1")
    b = ResultCache.fingerprint("demo", "SELECT 1")
    c = ResultCache.fingerprint("demo", "SELECT 2")
    assert a == b
    assert a != c
    assert len(a) == 64  # SHA-256 hex


@pytest.mark.asyncio
async def test_set_then_get_round_trip():
    fake = _FakeRedis()
    cache = ResultCache(client=fake)  # type: ignore[arg-type]
    payload: dict[str, Any] = {"rows": [[1, 2]], "columns": ["a", "b"]}
    await cache.set("demo", "SELECT 1", payload)
    got = await cache.get("demo", "SELECT 1")
    assert got is not None
    assert got["rows"] == [[1, 2]]
    assert got["columns"] == ["a", "b"]
    assert "__cached_at" in got


@pytest.mark.asyncio
async def test_get_returns_none_when_missing():
    fake = _FakeRedis()
    cache = ResultCache(client=fake)  # type: ignore[arg-type]
    assert await cache.get("demo", "SELECT 1") is None


@pytest.mark.asyncio
async def test_set_is_silent_on_outage():
    fake = _FakeRedis(fail=True)
    cache = ResultCache(client=fake)  # type: ignore[arg-type]
    # Should not raise
    await cache.set("demo", "SELECT 1", {"rows": []})
    # And get should also degrade gracefully (returns None)
    assert await cache.get("demo", "SELECT 1") is None
