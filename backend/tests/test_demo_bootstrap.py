"""Regression tests for the demo-dataset bootstrap.

These guard against the chat-input bug where ``GET /datasets`` returned an
empty list for a fresh user: the demo engines were registered in memory but
no metadata rows were persisted, leaving the chat sidebar empty and the
chat input permanently disabled.
"""
from __future__ import annotations

import os
import tempfile
from typing import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select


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
    """Point the metadata DB at a fresh sqlite file and clear Redis."""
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


@pytest.mark.asyncio
async def test_bootstrap_creates_dataset_metadata_rows(temp_db: None) -> None:
    """``bootstrap_all_demos`` must persist Dataset rows for every demo."""
    from app.db.models import Dataset
    from app.db.session import SessionLocal, init_db
    from app.services.demo_data import (
        DEMO_KINDS,
        bootstrap_all_demos,
    )

    # Make sure the schema exists in the temp DB.
    await init_db()
    await bootstrap_all_demos()

    async with SessionLocal() as session:
        rows = (
            (await session.execute(select(Dataset).where(Dataset.is_demo.is_(True))))
            .scalars()
            .all()
        )
        names = {r.name for r in rows}

    # Every demo kind has a matching metadata row.
    assert names == set(DEMO_KINDS)
    for r in rows:
        assert r.kind == "demo"
        assert r.is_demo is True


@pytest.mark.asyncio
async def test_bootstrap_is_idempotent(temp_db: None) -> None:
    """Running bootstrap twice must not duplicate the demo rows."""
    from app.db.models import Dataset
    from app.db.session import SessionLocal, init_db
    from app.services.demo_data import (
        DEMO_KINDS,
        bootstrap_all_demos,
    )

    await init_db()
    await bootstrap_all_demos()
    await bootstrap_all_demos()  # second call should be a no-op for rows

    async with SessionLocal() as session:
        rows = (
            (await session.execute(select(Dataset).where(Dataset.is_demo.is_(True))))
            .scalars()
            .all()
        )

    assert len(rows) == len(DEMO_KINDS)


@pytest.mark.asyncio
async def test_list_datasets_returns_demos_after_bootstrap(
    temp_db: None,
) -> None:
    """End-to-end: after bootstrap, ``GET /datasets`` returns the demos."""
    from app.main import create_app

    app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test"
    ) as client:
        async with app.router.lifespan_context(app):
            # The unauthenticated path will 401; verify auth flow works first.
            r = await client.get("/api/v1/datasets")
            assert r.status_code in (401, 403), r.content

            # Register a user, log in, and list datasets.
            ts_email = f"bootstrap+{os.getpid()}@example.com"
            await client.post(
                "/api/v1/auth/register",
                json={"email": ts_email, "password": "Password123!", "full_name": "Bootstrap"},
            )
            login = await client.post(
                "/api/v1/auth/login",
                data={"username": ts_email, "password": "Password123!"},
            )
            assert login.status_code == 200, login.content
            token = login.json()["access_token"]
            client.headers["Authorization"] = f"Bearer {token}"

            r = await client.get("/api/v1/datasets")
            assert r.status_code == 200, r.content
            rows = r.json()
            assert len(rows) >= 5, f"expected at least 5 demo datasets, got {len(rows)}"
            assert all(d["is_demo"] for d in rows)
