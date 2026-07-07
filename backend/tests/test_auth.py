"""Auth endpoint tests."""
from __future__ import annotations

import os

import pytest
from httpx import ASGITransport, AsyncClient

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///:memory:")
os.environ.setdefault("OPENAI_API_KEY", "test")
os.environ.setdefault("APP_ENV", "development")


@pytest.mark.asyncio
async def test_register_login_me_flow():
    from app.db.session import init_db, SessionLocal
    from app.db.models import User
    from app.core.security import hash_password
    from sqlalchemy import select
    from app.main import create_app

    await init_db()
    app = create_app()

    async with SessionLocal() as s:
        existing = (await s.execute(select(User).where(User.email == "alice@x.com"))).scalar_one_or_none()
        if not existing:
            s.add(User(email="alice@x.com", hashed_password=hash_password("secret123"), role="viewer"))
            await s.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            "/api/v1/auth/login/json",
            json={"email": "alice@x.com", "password": "secret123"},
        )
        assert r.status_code == 200
        token = r.json()["access_token"]

        r = await ac.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert r.status_code == 200
        assert r.json()["email"] == "alice@x.com"


@pytest.mark.asyncio
async def test_login_with_wrong_password():
    from app.db.session import init_db, SessionLocal
    from app.db.models import User
    from app.core.security import hash_password
    from sqlalchemy import select
    from app.main import create_app

    await init_db()
    app = create_app()

    async with SessionLocal() as s:
        existing = (await s.execute(select(User).where(User.email == "bob@x.com"))).scalar_one_or_none()
        if not existing:
            s.add(User(email="bob@x.com", hashed_password=hash_password("right-pw"), role="viewer"))
            await s.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.post(
            "/api/v1/auth/login/json",
            json={"email": "bob@x.com", "password": "WRONG"},
        )
        assert r.status_code == 401