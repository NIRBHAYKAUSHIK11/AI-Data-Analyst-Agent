"""Tests for the API key endpoints (Phase 2)."""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.core.security import hash_password
from app.db.models import User
from app.db.session import SessionLocal, init_db
from app.main import create_app


@pytest.mark.asyncio
async def test_api_key_create_list_revoke_flow():
    await init_db()
    app = create_app()

    async with SessionLocal() as s:
        existing = (
            await s.execute(select(User).where(User.email == "keys@example.com"))
        ).scalar_one_or_none()
        if not existing:
            s.add(
                User(
                    email="keys@example.com",
                    hashed_password=hash_password("p4ssw0rd!"),
                    full_name="Key Tester",
                    role="analyst",
                    is_active=True,
                )
            )
            await s.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        login = await ac.post(
            "/api/v1/auth/login/json",
            json={"email": "keys@example.com", "password": "p4ssw0rd!"},
        )
        assert login.status_code == 200, login.text
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        # Create
        create = await ac.post(
            "/api/v1/api-keys", headers=headers, json={"name": "dbt nightly"}
        )
        assert create.status_code == 201, create.text
        body = create.json()
        assert body["name"] == "dbt nightly"
        assert body["secret"].startswith("ask_")
        assert body["prefix"] == body["secret"][:8]
        kid = body["id"]

        # List
        listed = await ac.get("/api/v1/api-keys", headers=headers)
        assert listed.status_code == 200
        rows = listed.json()
        assert any(r["id"] == kid for r in rows)
        # The list response must NOT leak the secret
        assert all("secret" not in r for r in rows)

        # Revoke
        deleted = await ac.delete(f"/api/v1/api-keys/{kid}", headers=headers)
        assert deleted.status_code == 204

        listed_after = await ac.get("/api/v1/api-keys", headers=headers)
        revoked = next(r for r in listed_after.json() if r["id"] == kid)
        assert revoked["revoked"] is True