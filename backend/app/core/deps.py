"""Reusable FastAPI dependencies: auth, RBAC, rate limiting."""
from __future__ import annotations

import uuid
from typing import Iterable

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_token
from app.db.models import User
from app.db.session import get_session

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


async def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    session: AsyncSession = Depends(get_session),
) -> User:
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        payload = decode_token(token)
        user_id = uuid.UUID(payload["sub"])
    except (ValueError, KeyError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def require_roles(*roles: str):
    """Factory that returns a dependency enforcing RBAC."""
    allowed: set[str] = set(roles)

    async def _checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role}' not allowed; need one of {sorted(allowed)}",
            )
        return user

    return _checker


async def rate_limit(request: Request, user: User = Depends(get_current_user)) -> User:
    """Sliding-window rate limit using Redis. Falls back to allow if Redis is down."""
    from app.core.config import settings
    from app.core.rate_limiter import RateLimiter

    limiter: RateLimiter = request.app.state.rate_limiter
    ok = await limiter.hit(f"user:{user.id}", limit=settings.rate_limit_per_min, window_s=60)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded; slow down a bit.",
        )
    return user
