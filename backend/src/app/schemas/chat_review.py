from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field

from app.db.enums import MessageRole, MessageStatus


class ChatSummary(BaseModel):
    id: uuid.UUID
    title: str
    owner_email: str | None = None
    public_session_id: uuid.UUID | None = None
    message_count: int = Field(ge=0)
    last_message_at: datetime | None = None
    created_at: datetime


class ChatPage(BaseModel):
    items: list[ChatSummary]
    total: int = Field(ge=0)
    limit: int
    offset: int


class ChatMessageRead(BaseModel):
    id: uuid.UUID
    role: MessageRole
    content: str
    source_count: int = Field(ge=0)
    status: MessageStatus
    latency_ms: int | None = None
    first_token_ms: int | None = None
    created_at: datetime


class ChatDetail(BaseModel):
    conversation: ChatSummary
    messages: list[ChatMessageRead]
