"""Regression tests for the /health/ready readiness probe.

These exist specifically to guard against the previous bug where Redis was
checked with the wrong shape (``async with`` over a coroutine that returns
``None``). The expected behavior is:

* When ``REDIS_URL`` is blank, the redis check is reported as ``"disabled"``
  and does not flip the overall status to ``"degraded"``.
* When Redis is configured but unreachable, the check is reported as
  ``"unreachable"`` and overall status becomes ``"degraded"``.
* The metadata DB check round-trips successfully against an in-memory SQLite
  database.
"""
from __future__ import annotations

import os
import tempfile
from typing import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient


def _set_redis_url(value: str) -> None:
    """Point every ``app.*`` module's ``settings`` binding at one instance.

    Re-instantiates ``Settings()`` (so Pydantic picks up the current env)
    and rewrites the ``settings`` attribute on every ``app.*`` module that
    imported it. We avoid reloading modules because that would invalidate
    pre-instantiated singletons (rate limiter, cache, app instance).
    """
    import sys

    from app.core import config

    config.get_settings.cache_clear()
    new_settings = config.Settings()
    # If the env didn't take (e.g. blank string vs default), override directly.
    if new_settings.redis_url != value:
        new_settings.redis_url = value

    # Update the canonical module first.
    config.settings = new_settings

    # Walk every imported ``app.*`` module and rebind their ``settings``.
    for mod_name, module in list(sys.modules.items()):
        if not mod_name.startswith("app."):
            continue
        if not hasattr(module, "settings"):
            continue
        try:
            setattr(module, "settings", new_settings)
        except Exception:
            pass


@pytest.fixture
def temp_db(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[None]:
    """Point the metadata DB at an ephemeral sqlite file and blank Redis."""
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{tmp.name}")
    monkeypatch.delenv("REDIS_URL", raising=False)
    monkeypatch.setenv("REDIS_URL", "")
    monkeypatch.setenv("APP_ENV", "development")
    _set_redis_url("")
    yield
    _set_redis_url("")
    try:
        os.unlink(tmp.name)
    except OSError:
        pass


@pytest.fixture
async def app_client(temp_db: None) -> AsyncIterator[AsyncClient]:
    # Imported lazily so the env-var overrides from ``temp_db`` apply first.
    from app.main import create_app

    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        # Trigger the lifespan so ``rate_limiter`` and DB are initialized.
        async with app.router.lifespan_context(app):
            yield client


@pytest.mark.asyncio
async def test_health_ready_redis_disabled_when_url_blank(
    app_client: AsyncClient,
) -> None:
    response = await app_client.get("/health/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["checks"]["redis"] == "disabled"
    assert body["checks"]["metadata_db"] == "ok"
    # No LLM key configured in the test env → soft fail, but the redis
    # blank state must not push the overall status to ``degraded`` on its
    # own. Only the metadata DB is a hard requirement in development.
    assert body["status"] == "ok"


@pytest.mark.asyncio
async def test_health_ready_redis_unreachable_reports_degraded(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """When ``REDIS_URL`` points at an unreachable host, redis should be
    ``unreachable`` and the overall status must be ``degraded``."""
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{tmp.name}")
    # Port 6390 is reserved for Redis cluster bootstrap, almost always free.
    monkeypatch.setenv("REDIS_URL", "redis://127.0.0.1:6390/0")
    monkeypatch.setenv("APP_ENV", "development")
    _set_redis_url("redis://127.0.0.1:6390/0")

    from app.main import create_app

    app = create_app()
    try:
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            async with app.router.lifespan_context(app):
                response = await client.get("/health/ready")
        body = response.json()
        assert response.status_code == 200
        assert body["checks"]["redis"] == "unreachable"
        assert body["status"] == "degraded"
    finally:
        _set_redis_url("")
        try:
            os.unlink(tmp.name)
        except OSError:
            pass


@pytest.mark.asyncio
async def test_health_endpoint_liveness(app_client: AsyncClient) -> None:
    response = await app_client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

