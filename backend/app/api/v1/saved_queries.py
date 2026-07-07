"""Saved-query library: store + retrieve reusable queries."""
from __future__ import annotations

import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.db.models import SavedQuery, User
from app.db.session import get_session

router = APIRouter()


def _to_uuid(value: str) -> uuid.UUID:
    """Coerce a path-string id to UUID. Raises 404 on bad input."""
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Query not found")


class SavedQueryIn(BaseModel):
    name: str
    question: str
    sql: str
    dataset_id: Optional[str] = None
    visualization: Optional[dict] = None
    tags: List[str] = []


class SavedQueryOut(BaseModel):
    id: str
    name: str
    question: str
    sql: str
    dataset_id: Optional[str]
    visualization: Optional[dict]
    tags: List[str]
    created_at: str


@router.get("", response_model=List[SavedQueryOut])
async def list_queries(
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    rows = (
        await session.execute(
            select(SavedQuery)
            .where(SavedQuery.user_id == user.id)
            .order_by(SavedQuery.created_at.desc())
        )
    ).scalars().all()
    return [
        SavedQueryOut(
            id=str(r.id),
            name=r.name,
            question=r.question,
            sql=r.sql,
            dataset_id=str(r.dataset_id) if r.dataset_id else None,
            visualization=r.visualization,
            tags=list(r.tags or []),
            created_at=r.created_at.isoformat() if r.created_at else "",
        )
        for r in rows
    ]


@router.post("", response_model=SavedQueryOut, status_code=201)
async def save_query(
    payload: SavedQueryIn,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    q = SavedQuery(
        user_id=user.id,
        name=payload.name,
        question=payload.question,
        sql=payload.sql,
        dataset_id=payload.dataset_id,
        visualization=payload.visualization,
        tags=payload.tags or [],
    )
    session.add(q)
    await session.commit()
    await session.refresh(q)
    return SavedQueryOut(
        id=str(q.id),
        name=q.name,
        question=q.question,
        sql=q.sql,
        dataset_id=str(q.dataset_id) if q.dataset_id else None,
        visualization=q.visualization,
        tags=list(q.tags or []),
        created_at=q.created_at.isoformat() if q.created_at else "",
    )


@router.delete("/{query_id}", status_code=204)
async def delete_query(
    query_id: str,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    qid = _to_uuid(query_id)
    q = (
        await session.execute(
            select(SavedQuery).where(
                SavedQuery.id == qid, SavedQuery.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if not q:
        raise HTTPException(status_code=404, detail="Query not found")
    await session.delete(q)
    await session.commit()
    return None


class SavedQueryPatch(BaseModel):
    name: Optional[str] = None
    tags: Optional[List[str]] = None
    visualization: Optional[dict] = None


@router.patch("/{query_id}", response_model=SavedQueryOut)
async def patch_query(
    query_id: str,
    payload: SavedQueryPatch,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    qid = _to_uuid(query_id)
    q = (
        await session.execute(
            select(SavedQuery).where(
                SavedQuery.id == qid, SavedQuery.user_id == user.id
            )
        )
    ).scalar_one_or_none()
    if not q:
        raise HTTPException(status_code=404, detail="Query not found")
    if payload.name is not None:
        q.name = payload.name
    if payload.tags is not None:
        q.tags = payload.tags
    if payload.visualization is not None:
        q.visualization = payload.visualization
    await session.commit()
    await session.refresh(q)
    return SavedQueryOut(
        id=str(q.id),
        name=q.name,
        question=q.question,
        sql=q.sql,
        dataset_id=str(q.dataset_id) if q.dataset_id else None,
        visualization=q.visualization,
        tags=list(q.tags or []),
        created_at=q.created_at.isoformat() if q.created_at else "",
    )