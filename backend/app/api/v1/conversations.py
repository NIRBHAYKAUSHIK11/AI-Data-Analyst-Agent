"""Conversation + message history endpoints."""
from __future__ import annotations

import uuid
from typing import List, Optional

import structlog
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.db.models import Conversation, Message, User
from app.db.session import get_session

logger = structlog.get_logger(__name__)
router = APIRouter()


def _to_uuid(value: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except (ValueError, TypeError):
        raise HTTPException(status_code=404, detail="Conversation not found")


class MessageOut(BaseModel):
    id: str
    role: str
    content: str
    payload: Optional[dict] = None
    created_at: str


class ConversationOut(BaseModel):
    id: str
    title: Optional[str]
    dataset_id: Optional[str]
    created_at: str
    messages: List[MessageOut] = []


@router.get("", response_model=List[ConversationOut])
async def list_conversations(
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
    limit: int = 50,
):
    rows = (
        await session.execute(
            select(Conversation)
            .where(Conversation.user_id == user.id)
            .order_by(Conversation.created_at.desc())
            .limit(limit)
        )
    ).scalars().all()
    return [
        ConversationOut(
            id=str(c.id),
            title=c.title,
            dataset_id=str(c.dataset_id) if c.dataset_id else None,
            created_at=c.created_at.isoformat() if c.created_at else "",
        )
        for c in rows
    ]


@router.get("/{conversation_id}", response_model=ConversationOut)
async def get_conversation(
    conversation_id: str,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    cid = _to_uuid(conversation_id)
    conv = (
        await session.execute(
            select(Conversation).where(
                Conversation.id == cid,
                Conversation.user_id == user.id,
            )
        )
    ).scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return ConversationOut(
        id=str(conv.id),
        title=conv.title,
        dataset_id=str(conv.dataset_id) if conv.dataset_id else None,
        created_at=conv.created_at.isoformat() if conv.created_at else "",
        messages=[
            MessageOut(
                id=str(m.id),
                role=m.role,
                content=m.content,
                payload=m.payload,
                created_at=m.created_at.isoformat() if m.created_at else "",
            )
            for m in conv.messages
        ],
    )


@router.delete("/{conversation_id}", status_code=204)
async def delete_conversation(
    conversation_id: str,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    cid = _to_uuid(conversation_id)
    conv = (
        await session.execute(
            select(Conversation).where(
                Conversation.id == cid,
                Conversation.user_id == user.id,
            )
        )
    ).scalar_one_or_none()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    await session.delete(conv)
    await session.commit()
    return None