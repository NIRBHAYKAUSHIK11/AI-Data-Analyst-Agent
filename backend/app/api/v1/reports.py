"""Reports endpoints."""
from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.db.models import Report, User
from app.db.session import get_session

router = APIRouter()


def _to_uuid(value: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Report not found")


class ReportIn(BaseModel):
    title: str
    summary: str | None = None
    content: dict
    dataset_id: str | None = None
    is_public: bool = False


class ReportUpdate(BaseModel):
    title: str | None = None
    summary: str | None = None
    content: dict | None = None
    is_public: bool | None = None


class ReportOut(BaseModel):
    id: str
    title: str
    summary: str | None
    content: dict
    is_public: bool
    dataset_id: str | None
    created_at: str | None
    updated_at: str | None

    class Config:
        from_attributes = True


@router.get("", response_model=List[ReportOut])
async def list_reports(
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    rows = (
        await session.execute(
            select(Report).where((Report.user_id == user.id) | (Report.is_public.is_(True)))
        )
    ).scalars().all()
    return [
        ReportOut(
            id=str(r.id),
            title=r.title,
            summary=r.summary,
            content=r.content,
            is_public=r.is_public,
            dataset_id=str(r.dataset_id) if r.dataset_id else None,
            created_at=r.created_at.isoformat() if r.created_at else None,
            updated_at=r.updated_at.isoformat() if r.updated_at else None,
        )
        for r in rows
    ]


@router.post("", response_model=ReportOut, status_code=201)
async def create_report(
    payload: ReportIn,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    report = Report(
        user_id=user.id,
        dataset_id=payload.dataset_id,
        title=payload.title,
        summary=payload.summary,
        content=payload.content,
        is_public=payload.is_public,
    )
    session.add(report)
    await session.commit()
    await session.refresh(report)
    return _to_out(report)


@router.get("/{report_id}", response_model=ReportOut)
async def get_report(
    report_id: str,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    rid = _to_uuid(report_id)
    row = (
        await session.execute(
            select(Report).where(Report.id == rid)
        )
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Report not found")
    if not row.is_public and str(row.user_id) != str(user.id):
        raise HTTPException(status_code=403, detail="Not your report")
    return _to_out(row)


@router.patch("/{report_id}", response_model=ReportOut)
async def update_report(
    report_id: str,
    payload: ReportUpdate,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    rid = _to_uuid(report_id)
    row = (
        await session.execute(
            select(Report).where(Report.id == rid, Report.user_id == user.id)
        )
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Report not found")
    if payload.title is not None:
        row.title = payload.title
    if payload.summary is not None:
        row.summary = payload.summary
    if payload.content is not None:
        row.content = payload.content
    if payload.is_public is not None:
        row.is_public = payload.is_public
    await session.commit()
    await session.refresh(row)
    return _to_out(row)


@router.delete("/{report_id}", status_code=204)
async def delete_report(
    report_id: str,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    rid = _to_uuid(report_id)
    row = (
        await session.execute(
            select(Report).where(Report.id == rid, Report.user_id == user.id)
        )
    ).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Report not found")
    await session.delete(row)
    await session.commit()
    return None


def _to_out(r: Report) -> ReportOut:
    return ReportOut(
        id=str(r.id),
        title=r.title,
        summary=r.summary,
        content=r.content,
        is_public=r.is_public,
        dataset_id=str(r.dataset_id) if r.dataset_id else None,
        created_at=r.created_at.isoformat() if r.created_at else None,
        updated_at=r.updated_at.isoformat() if r.updated_at else None,
    )
