"""LangGraph state shared between every node in the analytics pipeline."""
from __future__ import annotations

import uuid
from typing import Any, Awaitable, Callable, Dict, List, Optional, TypedDict

# A "streamer" emits SSE-style events to the caller. Implemented as an
# async callback to avoid coupling LangGraph to FastAPI.
Streamer = Callable[[str, Any], Awaitable[None]]


class AgentState(TypedDict, total=False):
    # Inputs
    question: str
    dataset_key: str
    conversation_id: Optional[uuid.UUID]
    user_id: Optional[uuid.UUID]
    history: List[Dict[str, str]]
    streamer: Optional[Streamer]

    # Pipeline outputs
    schema_prompt: str
    schema: Dict[str, Any]
    sql: str
    sql_reasoning: str
    validation_issues: List[str]
    columns: List[str]
    rows: List[List[Any]]
    row_count: int
    duration_ms: int
    analytics: Dict[str, Any]
    chart: Optional[Dict[str, Any]]
    insight: str
    recommendations: Dict[str, Any]
    retries: int
    trace: List[Dict[str, Any]]

    # Errors
    error: Optional[str]
