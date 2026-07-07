"""Tests for the production-hardening middleware (Phase 3)."""
from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from app.db.session import init_db
from app.main import create_app


@pytest.mark.asyncio
async def test_security_headers_present():
    await init_db()
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/health")
        assert r.status_code == 200
        for h in (
            "X-Content-Type-Options",
            "X-Frame-Options",
            "Referrer-Policy",
            "Permissions-Policy",
            "Cross-Origin-Opener-Policy",
            "Content-Security-Policy",
        ):
            assert h in r.headers, f"Missing {h}"


@pytest.mark.asyncio
async def test_request_id_round_trips():
    await init_db()
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Client supplies id
        r = await ac.get("/health", headers={"X-Request-ID": "trace-123"})
        assert r.headers.get("X-Request-ID") == "trace-123"

        # No id supplied → server generates one (UUID4-shaped)
        r = await ac.get("/health")
        rid = r.headers.get("X-Request-ID", "")
        assert len(rid) >= 8


@pytest.mark.asyncio
async def test_timing_header_present():
    await init_db()
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r = await ac.get("/health")
        assert "X-Process-Time-ms" in r.headers
        assert int(r.headers["X-Process-Time-ms"]) >= 0