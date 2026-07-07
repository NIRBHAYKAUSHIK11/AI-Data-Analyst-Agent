"""LangSmith configuration.

LangSmith tracing is controlled by ``LANGSMITH_TRACING``. When enabled and a
key is present, every LangGraph run + LangChain call is automatically
captured. The agents themselves use ``@traceable`` where useful.
"""
from __future__ import annotations

import os

import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)


def configure_langsmith() -> None:
    """Enable LangSmith tracing if configured. Safe to call repeatedly."""
    if not settings.langsmith_tracing:
        return
    if not settings.langsmith_api_key:
        logger.warning("langsmith.tracing_disabled", reason="missing api key")
        return

    os.environ["LANGCHAIN_TRACING_V2"] = "true"
    os.environ["LANGCHAIN_API_KEY"] = settings.langsmith_api_key
    os.environ["LANGCHAIN_PROJECT"] = settings.langsmith_project or "ai-data-analyst-agent"
    logger.info(
        "langsmith.tracing_enabled",
        project=os.environ["LANGCHAIN_PROJECT"],
    )