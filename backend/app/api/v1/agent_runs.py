"""Agent-run inspection endpoints (developer / admin)."""
from __future__ import annotations

from typing import List

import structlog
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user, require_roles
from app.db.models import AgentRun, User
from app.db.session import get_session

logger = structlog.get_logger(__name__)
router = APIRouter()


class AgentRunOut(BaseModel):
    id: str
    question: str
    final_sql: str | None
    status: str
    duration_ms: int | None
    created_at: str


@router.get("", response_model=List[AgentRunOut])
async def list_runs(
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
    limit: int = 50,
):
    rows = (
        await session.execute(
            select(AgentRun)
            .where(AgentRun.user_id == user.id)
            .order_by(AgentRun.created_at.desc())
            .limit(limit)
        )
    ).scalars().all()
    return [
        AgentRunOut(
            id=str(r.id),
            question=r.question,
            final_sql=r.final_sql,
            status=r.status,
            duration_ms=r.duration_ms,
            created_at=r.created_at.isoformat() if r.created_at else "",
        )
        for r in rows
    ]


@router.get("/{run_id}")
async def get_run(
    run_id: str,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    run = (
        await session.execute(
            select(AgentRun).where(AgentRun.id == run_id, AgentRun.user_id == user.id)
        )
    ).scalar_one_or_none()
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    return {
        "id": str(run.id),
        "question": run.question,
        "final_sql": run.final_sql,
        "status": run.status,
        "duration_ms": run.duration_ms,
        "trace": run.trace,
        "created_at": run.created_at.isoformat() if run.created_at else "",
    }


@router.get("/admin/all", response_model=List[AgentRunOut])
async def list_all_runs(
    session: AsyncSession = Depends(get_session),
    _admin: User = Depends(require_roles("admin")),
    limit: int = 100,
):
    rows = (
        await session.execute(
            select(AgentRun).order_by(AgentRun.created_at.desc()).limit(limit)
        )
    ).scalars().all()
    return [
        AgentRunOut(
            id=str(r.id),
            question=r.question,
            final_sql=r.final_sql,
            status=r.status,
            duration_ms=r.duration_ms,
            created_at=r.created_at.isoformat() if r.created_at else "",
        )
        for r in rows
    ]