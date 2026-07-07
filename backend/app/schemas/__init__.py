"""Pydantic DTOs shared across services and API routes."""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---- Auth ----
class Token(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)
    full_name: Optional[str] = None
    role: Literal["admin", "analyst", "viewer"] = "viewer"


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    email: EmailStr
    full_name: Optional[str] = None
    role: str
    is_active: bool
    created_at: datetime


# ---- Datasets ----
class DatasetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    name: str
    description: Optional[str]
    kind: str
    is_demo: bool
    created_at: datetime


class DatasetConnect(BaseModel):
    name: str
    description: Optional[str] = None
    kind: Literal["postgres", "mysql", "sqlite", "sqlserver"]
    connection_url: str


# ---- Conversation / Messages ----
class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    role: str
    content: str
    payload: Optional[dict[str, Any]] = None
    created_at: datetime


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
    title: Optional[str]
    dataset_id: Optional[uuid.UUID]
    created_at: datetime
    messages: list[MessageOut] = []


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=2000)
    dataset_id: uuid.UUID
    conversation_id: Optional[uuid.UUID] = None
    stream: bool = True


class AskChunk(BaseModel):
    """Server-Sent Event chunk for streaming responses."""
    type: Literal["status", "sql", "rows", "chart", "insight", "recommendation", "error", "done"]
    content: Any
