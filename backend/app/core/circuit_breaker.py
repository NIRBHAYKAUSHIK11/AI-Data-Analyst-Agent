"""Simple circuit breaker for outbound calls (LLM, external APIs).

A circuit breaker trips after N consecutive failures within W seconds and
remains open for COOLDOWN seconds before allowing a single probe. This
prevents a flapping upstream from saturating request workers and
producing a tight cascade of 5xx.
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass
from typing import Awaitable, Callable, Optional, TypeVar

import structlog

logger = structlog.get_logger(__name__)
T = TypeVar("T")


@dataclass
class _State:
    failures: int = 0
    opened_at: float = 0.0


class CircuitBreakerOpen(Exception):
    """Raised when a call is rejected because the breaker is open."""


class CircuitBreaker:
    def __init__(
        self,
        name: str,
        *,
        failure_threshold: int = 5,
        window_seconds: float = 30.0,
        cooldown_seconds: float = 30.0,
    ) -> None:
        self.name = name
        self.failure_threshold = failure_threshold
        self.window_seconds = window_seconds
        self.cooldown_seconds = cooldown_seconds
        self._state = _State()
        self._lock = asyncio.Lock()

    @property
    def is_open(self) -> bool:
        # We only "open" once the threshold has actually been crossed. Until
        # then, the breaker is closed and lets traffic through.
        if self._state.failures < self.failure_threshold:
            return False
        if self._state.opened_at == 0.0:
            return False
        if time.monotonic() - self._state.opened_at > self.cooldown_seconds:
            return False
        return True

    async def call(self, fn: Callable[..., Awaitable[T]], *args, **kwargs) -> T:
        async with self._lock:
            if self.is_open:
                raise CircuitBreakerOpen(
                    f"Circuit '{self.name}' is open; retry after cooldown"
                )
        try:
            result = await fn(*args, **kwargs)
        except Exception:
            await self._record_failure()
            raise
        await self._record_success()
        return result

    async def _record_failure(self) -> None:
        async with self._lock:
            self._state.failures += 1
            if self._state.failures >= self.failure_threshold and self._state.opened_at == 0.0:
                self._state.opened_at = time.monotonic()
                logger.warning(
                    "circuit_breaker.tripped",
                    name=self.name,
                    failures=self._state.failures,
                )

    async def _record_success(self) -> None:
        async with self._lock:
            if self._state.failures:
                logger.info(
                    "circuit_breaker.recovered",
                    name=self.name,
                    prior_failures=self._state.failures,
                )
            self._state.failures = 0
            self._state.opened_at = 0.0


# Module-level breakers — one per upstream class.
_breakers: dict[str, CircuitBreaker] = {}


def get_breaker(
    name: str,
    *,
    failure_threshold: int = 5,
    window_seconds: float = 30.0,
    cooldown_seconds: float = 30.0,
) -> CircuitBreaker:
    """Return (or lazily create) a named circuit breaker."""
    if name not in _breakers:
        _breakers[name] = CircuitBreaker(
            name,
            failure_threshold=failure_threshold,
            window_seconds=window_seconds,
            cooldown_seconds=cooldown_seconds,
        )
    return _breakers[name]