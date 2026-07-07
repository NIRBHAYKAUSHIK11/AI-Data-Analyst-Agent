"""Tests for the saved-queries endpoints (Phase 2)."""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.core.security import hash_password
from app.db.models import User
from app.db.session import SessionLocal, init_db
from app.main import create_app


@pytest.mark.asyncio
async def test_saved_queries_crud_roundtrip():
    await init_db()
    app = create_app()

    # Seed an analyst user (idempotent)
    async with SessionLocal() as s:
        existing = (
            await s.execute(select(User).where(User.email == "sq@example.com"))
        ).scalar_one_or_none()
        if not existing:
            s.add(
                User(
                    email="sq@example.com",
                    hashed_password=hash_password("p4ssw0rd!"),
                    full_name="Saved Query Tester",
                    role="analyst",
                    is_active=True,
                )
            )
            await s.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Login as the analyst
        login = await ac.post(
            "/api/v1/auth/login/json",
            json={"email": "sq@example.com", "password": "p4ssw0rd!"},
        )
        assert login.status_code == 200, login.text
        token = login.json()["access_token"]
        headers = {"Authorization": f"Bearer {token}"}

        # Create
        create = await ac.post(
            "/api/v1/saved-queries",
            headers=headers,
            json={
                "name": "Top customers",
                "question": "Who are my top customers?",
                "sql": "SELECT name FROM customers ORDER BY spend DESC LIMIT 10",
                "tags": ["vip", "weekly"],
            },
        )
        assert create.status_code == 201, create.text
        body = create.json()
        assert body["name"] == "Top customers"
        assert body["tags"] == ["vip", "weekly"]
        qid = body["id"]

        # List
        listed = await ac.get("/api/v1/saved-queries", headers=headers)
        assert listed.status_code == 200
        assert any(q["id"] == qid for q in listed.json())

        # Patch tags
        patched = await ac.patch(
            f"/api/v1/saved-queries/{qid}",
            headers=headers,
            json={"tags": ["vip", "monthly", "exec"]},
        )
        assert patched.status_code == 200
        assert patched.json()["tags"] == ["vip", "monthly", "exec"]

        # Delete
        deleted = await ac.delete(f"/api/v1/saved-queries/{qid}", headers=headers)
        assert deleted.status_code == 204

        # Confirm gone
        listed_after = await ac.get("/api/v1/saved-queries", headers=headers)
        assert listed_after.status_code == 200
        assert all(q["id"] != qid for q in listed_after.json())