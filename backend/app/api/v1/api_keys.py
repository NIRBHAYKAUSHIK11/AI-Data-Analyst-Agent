"""API key management — programmatic access via Bearer tokens."""
from __future__ import annotations

import hashlib
import secrets
import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.core.security import hash_password
from app.db.models import ApiKey, User
from app.db.session import get_session

router = APIRouter()


def _to_uuid(value: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Key not found")


class ApiKeyOut(BaseModel):
    id: str
    name: str
    prefix: str
    last_used_at: str | None
    created_at: str
    revoked: bool


class ApiKeyCreated(ApiKeyOut):
    """Response returned only at creation time — includes the secret once."""

    secret: str


def _new_key() -> tuple[str, str, str]:
    """Return (prefix, plain_secret, hashed_secret)."""
    plain = f"ask_{secrets.token_urlsafe(32)}"
    prefix = plain[:8]
    return prefix, plain, hash_password(plain)


@router.get("", response_model=List[ApiKeyOut])
async def list_keys(
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    rows = (
        await session.execute(
            select(ApiKey).where(ApiKey.user_id == user.id).order_by(ApiKey.created_at.desc())
        )
    ).scalars().all()
    return [
        ApiKeyOut(
            id=str(k.id),
            name=k.name,
            prefix=k.prefix,
            last_used_at=k.last_used_at.isoformat() if k.last_used_at else None,
            created_at=k.created_at.isoformat() if k.created_at else "",
            revoked=k.revoked,
        )
        for k in rows
    ]


@router.post("", response_model=ApiKeyCreated, status_code=201)
async def create_key(
    payload: dict,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    name = (payload or {}).get("name") or "default"
    prefix, plain, hashed = _new_key()
    key = ApiKey(user_id=user.id, name=name, prefix=prefix, hashed_secret=hashed)
    session.add(key)
    await session.commit()
    await session.refresh(key)
    return ApiKeyCreated(
        id=str(key.id),
        name=key.name,
        prefix=prefix,
        last_used_at=None,
        created_at=key.created_at.isoformat() if key.created_at else "",
        revoked=False,
        secret=plain,
    )


@router.delete("/{key_id}", status_code=204)
async def revoke_key(
    key_id: str,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    kid = _to_uuid(key_id)
    key = (
        await session.execute(
            select(ApiKey).where(ApiKey.id == kid, ApiKey.user_id == user.id)
        )
    ).scalar_one_or_none()
    if not key:
        raise HTTPException(status_code=404, detail="Key not found")
    key.revoked = True
    await session.commit()
    return None