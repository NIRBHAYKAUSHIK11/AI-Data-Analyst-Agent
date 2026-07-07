"""Regression tests for the chat-query pipeline.

These exist because of the bug where the chat UI sent a dataset UUID to
``POST /api/v1/query`` but the agent graph used it as a connection key —
``ConnectionManager.get(<uuid>)`` raised ``KeyError("Unknown connection key")``.

The fix resolves ``Dataset.id`` (UUID) to ``Dataset.name`` (registry key)
inside the query endpoint before the agent runs.
"""
from __future__ import annotations

import os
import tempfile
from typing import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient


def _set_redis_url(value: str) -> None:
    """Force the ``settings`` singleton (and all module copies) to a URL."""
    import sys

    from app.core import config

    config.get_settings.cache_clear()
    new_settings = config.Settings()
    if new_settings.redis_url != value:
        new_settings.redis_url = value
    config.settings = new_settings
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
    tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    tmp.close()
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{tmp.name}")
    monkeypatch.delenv("REDIS_URL", raising=False)
    monkeypatch.setenv("REDIS_URL", "")
    monkeypatch.setenv("APP_ENV", "development")
    # Make sure no real LLM is contacted; LLMClient treats an empty key
    # as a configuration error that the resolver test doesn't care about.
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "")
    _set_redis_url("")
    yield
    _set_redis_url("")
    try:
        os.unlink(tmp.name)
    except OSError:
        pass


async def _login_and_get_token(client: AsyncClient, email: str) -> str:
    await client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123!", "full_name": "Q"},
    )
    r = await client.post(
        "/api/v1/auth/login",
        data={"username": email, "password": "Password123!"},
    )
    assert r.status_code == 200, r.content
    return r.json()["access_token"]


@pytest.mark.asyncio
async def test_query_resolver_turns_uuid_into_registry_key(
    temp_db: None,
) -> None:
    """The endpoint must translate ``Dataset.id`` (UUID) into the registry
    key (``Dataset.name``) before invoking the agent graph. We verify the
    translation at the boundary — directly against the resolver — so the
    test does not depend on a working LLM."""
    from sqlalchemy import select

    from app.api.v1.query import _resolve_dataset_key
    from app.db.models import Dataset
    from app.db.session import SessionLocal, init_db
    from app.main import create_app
    from app.services.connection_manager import ConnectionManager

    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        async with app.router.lifespan_context(app):
            # The lifespan already runs ``bootstrap_all_demos`` which seeds
            # the in-memory engines; we just need the SQLite schema ready
            # for the metadata queries.
            await init_db()

            async with SessionLocal() as session:
                ecommerce = (
                    await session.execute(
                        select(Dataset).where(Dataset.name == "demo_ecommerce")
                    )
                ).scalar_one()
                ecommerce_uuid = ecommerce.id

            # Confirm the registry actually has the demo key.
            assert "demo_ecommerce" in ConnectionManager._registry

            # The resolver must return the registry key, not the UUID.
            async with SessionLocal() as session:
                key = await _resolve_dataset_key(session, ecommerce_uuid)
            assert key == "demo_ecommerce"


@pytest.mark.asyncio
async def test_query_resolver_rejects_unknown_dataset_uuid(
    temp_db: None,
) -> None:
    """A UUID that doesn't match any Dataset row must 404 from the endpoint."""
    import uuid

    from fastapi import HTTPException

    from app.api.v1.query import _resolve_dataset_key
    from app.db.session import SessionLocal, init_db
    from app.main import create_app

    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        async with app.router.lifespan_context(app):
            await init_db()

            try:
                async with SessionLocal() as session:
                    await _resolve_dataset_key(
                        session, uuid.UUID("00000000-0000-0000-0000-000000000000")
                    )
            except HTTPException as exc:
                assert exc.status_code == 404, exc.detail
            else:
                raise AssertionError("expected HTTPException 404 for unknown UUID")


@pytest.mark.asyncio
async def test_query_endpoint_does_not_raise_unknown_connection_key(
    temp_db: None,
) -> None:
    """End-to-end smoke: a real POST /api/v1/query with a demo UUID must
    never surface the old ``Unknown connection key`` error. (The LLM may
    legitimately fail in CI without a key; we accept any response that
    doesn't include the connection-key message.)"""
    from app.main import create_app

    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test", timeout=30.0
    ) as client:
        async with app.router.lifespan_context(app):
            email = f"q+{os.getpid()}@example.com"
            token = await _login_and_get_token(client, email)
            client.headers["Authorization"] = f"Bearer {token}"

            datasets = (await client.get("/api/v1/datasets")).json()
            assert datasets, "demo datasets should be bootstrapped"
            ecommerce = next(d for d in datasets if d["name"] == "demo_ecommerce")

            body = {
                "question": "How many customers are in the customers table?",
                "dataset_id": ecommerce["id"],
                "stream": False,
            }
            r = await client.post("/api/v1/query", json=body)
            assert "Unknown connection key" not in r.text, r.text
