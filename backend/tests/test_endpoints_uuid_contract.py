"""End-to-end tests for the conversations, reports, datasets and admin APIs.

These tests pin down the UUID-string coercion contract that bit production
earlier. Any future regression that breaks ``WHERE uuid_col == path_string``
will surface here.
"""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.core.security import hash_password
from app.db.models import User
from app.db.session import SessionLocal, init_db
from app.main import create_app


async def _ensure_user(email: str, role: str = "analyst") -> None:
    async with SessionLocal() as s:
        existing = (
            await s.execute(select(User).where(User.email == email))
        ).scalar_one_or_none()
        if not existing:
            s.add(
                User(
                    email=email,
                    hashed_password=hash_password("p4ssw0rd!"),
                    full_name=email.split("@")[0].title(),
                    role=role,
                    is_active=True,
                )
            )
            await s.commit()


async def _login(ac: AsyncClient, email: str) -> str:
    r = await ac.post(
        "/api/v1/auth/login/json",
        json={"email": email, "password": "p4ssw0rd!"},
    )
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.mark.asyncio
async def test_reports_crud_roundtrip():
    await init_db()
    app = create_app()
    await _ensure_user("rep@example.com")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        token = await _login(ac, "rep@example.com")
        headers = {"Authorization": f"Bearer {token}"}

        create = await ac.post(
            "/api/v1/reports",
            headers=headers,
            json={
                "title": "Q3 summary",
                "summary": "Top-line numbers for Q3",
                "content": {"kpis": ["revenue"]},
            },
        )
        assert create.status_code in (200, 201), create.text
        rid = create.json()["id"]

        # PATCH
        patched = await ac.patch(
            f"/api/v1/reports/{rid}",
            headers=headers,
            json={"summary": "Updated summary"},
        )
        assert patched.status_code == 200, patched.text
        assert patched.json()["summary"] == "Updated summary"

        # DELETE
        deleted = await ac.delete(f"/api/v1/reports/{rid}", headers=headers)
        assert deleted.status_code == 204


@pytest.mark.asyncio
async def test_conversation_delete_with_invalid_id_404():
    await init_db()
    app = create_app()
    await _ensure_user("conv@example.com")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        token = await _login(ac, "conv@example.com")
        headers = {"Authorization": f"Bearer {token}"}
        r = await ac.delete("/api/v1/conversations/not-a-uuid", headers=headers)
        assert r.status_code == 404


@pytest.mark.asyncio
async def test_admin_users_endpoints_require_admin():
    await init_db()
    app = create_app()
    await _ensure_user("admin@example.com", role="admin")
    await _ensure_user("user@example.com", role="analyst")
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # analyst is rejected
        analyst_token = await _login(ac, "user@example.com")
        r = await ac.get(
            "/api/v1/admin/users",
            headers={"Authorization": f"Bearer {analyst_token}"},
        )
        assert r.status_code == 403

        # admin can list
        admin_token = await _login(ac, "admin@example.com")
        r = await ac.get(
            "/api/v1/admin/users",
            headers={"Authorization": f"Bearer {admin_token}"},
        )
        assert r.status_code == 200
        assert any(u["email"] == "user@example.com" for u in r.json())