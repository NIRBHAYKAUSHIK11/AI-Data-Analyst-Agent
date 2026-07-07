"""Tests for the circuit breaker (Phase 3)."""
from __future__ import annotations

import pytest

from app.core.circuit_breaker import CircuitBreaker, CircuitBreakerOpen, get_breaker


@pytest.mark.asyncio
async def test_breaker_opens_after_threshold():
    cb = CircuitBreaker("test", failure_threshold=3, cooldown_seconds=10)

    async def boom():
        raise RuntimeError("down")

    for _ in range(3):
        with pytest.raises(RuntimeError):
            await cb.call(boom)

    with pytest.raises(CircuitBreakerOpen):
        await cb.call(boom)


@pytest.mark.asyncio
async def test_breaker_resets_on_success():
    cb = CircuitBreaker("test2", failure_threshold=2, cooldown_seconds=10)

    async def boom():
        raise RuntimeError("down")

    async def ok():
        return 42

    for _ in range(2):
        with pytest.raises(RuntimeError):
            await cb.call(boom)
    # Open
    with pytest.raises(CircuitBreakerOpen):
        await cb.call(boom)
    # Simulate cooldown elapsed
    cb._state.opened_at = 0.0
    result = await cb.call(ok)
    assert result == 42
    assert cb._state.failures == 0


@pytest.mark.asyncio
async def test_get_breaker_returns_singleton():
    a = get_breaker("singleton-test")
    b = get_breaker("singleton-test")
    assert a is b