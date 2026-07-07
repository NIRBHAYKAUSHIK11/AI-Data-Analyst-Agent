"""Admin endpoints: user management, dataset list, audit log view."""
from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import require_roles
from app.core.security import hash_password
from app.db.models import ApiKey, AuditLog, Dataset, User
from app.db.session import get_session

router = APIRouter()


def _to_uuid(value: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="User not found")


class UserOut(BaseModel):
    id: str
    email: str
    full_name: str | None
    role: str
    is_active: bool
    created_at: str


class UserUpdate(BaseModel):
    role: str | None = None
    is_active: bool | None = None
    full_name: str | None = None


class AuditOut(BaseModel):
    id: int
    user_id: str | None
    action: str
    target: str | None
    ip: str | None
    created_at: str


@router.get("/users", response_model=List[UserOut])
async def list_users(
    session: AsyncSession = Depends(get_session),
    _admin: User = Depends(require_roles("admin")),
):
    rows = (await session.execute(select(User).order_by(User.created_at.desc()))).scalars().all()
    return [
        UserOut(
            id=str(u.id),
            email=u.email,
            full_name=u.full_name,
            role=u.role,
            is_active=u.is_active,
            created_at=u.created_at.isoformat() if u.created_at else "",
        )
        for u in rows
    ]


@router.patch("/users/{user_id}", response_model=UserOut)
async def update_user(
    user_id: str,
    payload: UserUpdate,
    session: AsyncSession = Depends(get_session),
    _admin: User = Depends(require_roles("admin")),
):
    uid = _to_uuid(user_id)
    user = (
        await session.execute(select(User).where(User.id == uid))
    ).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if payload.role is not None:
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.full_name is not None:
        user.full_name = payload.full_name
    await session.commit()
    await session.refresh(user)
    return UserOut(
        id=str(user.id),
        email=user.email,
        full_name=user.full_name,
        role=user.role,
        is_active=user.is_active,
        created_at=user.created_at.isoformat() if user.created_at else "",
    )


@router.delete("/users/{user_id}", status_code=204)
async def delete_user(
    user_id: str,
    session: AsyncSession = Depends(get_session),
    admin: User = Depends(require_roles("admin")),
):
    uid = _to_uuid(user_id)
    user = (
        await session.execute(select(User).where(User.id == uid))
    ).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if str(user.id) == str(admin.id):
        raise HTTPException(status_code=400, detail="You cannot delete yourself")
    await session.delete(user)
    await session.commit()
    return None


@router.get("/audit", response_model=List[AuditOut])
async def list_audit(
    session: AsyncSession = Depends(get_session),
    _admin: User = Depends(require_roles("admin")),
    limit: int = 200,
):
    rows = (
        await session.execute(
            select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit)
        )
    ).scalars().all()
    return [
        AuditOut(
            id=r.id,
            user_id=str(r.user_id) if r.user_id else None,
            action=r.action,
            target=r.target,
            ip=r.ip,
            created_at=r.created_at.isoformat() if r.created_at else "",
        )
        for r in rows
    ]


class DatasetOut(BaseModel):
    id: str
    name: str
    kind: str
    is_demo: bool
    created_at: str


@router.get("/datasets", response_model=List[DatasetOut])
async def list_datasets(
    session: AsyncSession = Depends(get_session),
    _admin: User = Depends(require_roles("admin")),
):
    rows = (
        await session.execute(select(Dataset).order_by(Dataset.created_at.desc()))
    ).scalars().all()
    return [
        DatasetOut(
            id=str(d.id),
            name=d.name,
            kind=str(d.kind),
            is_demo=bool(d.is_demo),
            created_at=d.created_at.isoformat() if d.created_at else "",
        )
        for d in rows
    ]


__all__ = ["router"]  # noqa: F401