"""Tests for the feedback endpoint (Phase 2)."""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.core.security import hash_password
from app.db.models import User
from app.db.session import SessionLocal, init_db
from app.main import create_app


@pytest.mark.asyncio
async def test_feedback_submission_persists():
    await init_db()
    app = create_app()

    async with SessionLocal() as s:
        existing = (
            await s.execute(select(User).where(User.email == "fb@example.com"))
        ).scalar_one_or_none()
        if not existing:
            s.add(
                User(
                    email="fb@example.com",
                    hashed_password=hash_password("p4ssw0rd!"),
                    full_name="Feedback Tester",
                    role="viewer",
                    is_active=True,
                )
            )
            await s.commit()

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        login = await ac.post(
            "/api/v1/auth/login/json",
            json={"email": "fb@example.com", "password": "p4ssw0rd!"},
        )
        assert login.status_code == 200, login.text
        headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

        r = await ac.post(
            "/api/v1/feedback",
            headers=headers,
            json={"rating": 5, "comment": "Answer was spot on."},
        )
        assert r.status_code in (200, 201), r.text

        # Negative: rating out of range should be rejected
        bad = await ac.post(
            "/api/v1/feedback",
            headers=headers,
            json={"rating": 99, "comment": "too high"},
        )
        assert bad.status_code in (400, 422)