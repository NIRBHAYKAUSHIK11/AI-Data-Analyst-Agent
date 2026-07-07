"""Feedback endpoint — thumbs up/down + free-text comments."""
from __future__ import annotations

import structlog
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.deps import get_current_user
from app.db.models import Feedback, User
from app.db.session import get_session

logger = structlog.get_logger(__name__)
router = APIRouter()


class FeedbackIn(BaseModel):
    conversation_id: str | None = None
    message_id: str | None = None
    rating: int = Field(..., ge=1, le=5)
    comment: str | None = None


@router.post("", status_code=201)
async def submit_feedback(
    payload: FeedbackIn,
    session: AsyncSession = Depends(get_session),
    user: User = Depends(get_current_user),
):
    fb = Feedback(
        user_id=user.id,
        conversation_id=payload.conversation_id,
        message_id=payload.message_id,
        rating=payload.rating,
        comment=payload.comment,
    )
    session.add(fb)
    await session.commit()
    return {"status": "ok", "id": fb.id}