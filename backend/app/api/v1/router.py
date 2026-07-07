"""API v1 router aggregator."""
from __future__ import annotations

from fastapi import APIRouter

from app.api.v1 import (
    admin,
    agent_runs,
    analytics,
    api_keys,
    auth,
    conversations,
    datasets,
    feedback,
    query,
    reports,
    saved_queries,
)

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["auth"])
api_router.include_router(datasets.router, prefix="/datasets", tags=["datasets"])
api_router.include_router(query.router, prefix="/query", tags=["query"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])
api_router.include_router(analytics.router, prefix="/analytics", tags=["analytics"])
api_router.include_router(conversations.router, prefix="/conversations", tags=["conversations"])
api_router.include_router(saved_queries.router, prefix="/saved-queries", tags=["saved-queries"])
api_router.include_router(feedback.router, prefix="/feedback", tags=["feedback"])
api_router.include_router(agent_runs.router, prefix="/agents", tags=["agents"])
api_router.include_router(api_keys.router, prefix="/api-keys", tags=["api-keys"])
api_router.include_router(admin.router, prefix="/admin", tags=["admin"])
