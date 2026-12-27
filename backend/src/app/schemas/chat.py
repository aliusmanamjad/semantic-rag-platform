"""Pydantic boundary models for conversations, messages and SSE events."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from rag.domain.answer import ConfidenceLevel, EvidenceLevel


class SourceRead(BaseModel):
    document_name: str
    page: int = Field(ge=1)
    chunk_id: str
    score: float


class RagAnswerRead(BaseModel):
    answer: str
    sources: list[SourceRead]
    evidence_level: EvidenceLevel
    confidence: ConfidenceLevel
    retrieval_meta: dict[str, object] = Field(default_factory=dict)


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    role: Literal["user", "assistant"]
    content: str
    sources: list[SourceRead] = Field(default_factory=list)
    status: Literal["complete", "incomplete"]
    created_at: datetime


class MessagePage(BaseModel):
    items: list[MessageRead]
    total: int
    limit: int
    offset: int


class ConversationWrite(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=160)


class ConversationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int


class ConversationPage(BaseModel):
    items: list[ConversationRead]
    total: int
    limit: int
    offset: int


class RagQueryRequest(BaseModel):
    question: str = Field(min_length=1)
    conversation_id: uuid.UUID | None = None
    history: list[MessageRead] | None = None
    # Temporary UAT correlation id so public answers and feedback share one ref.
    message_ref: str | None = Field(default=None, min_length=1, max_length=64)


class PublicSessionRead(BaseModel):
    expires_at: datetime
    uat_name: str | None = None
    uat_contact: str | None = None
    uat_registered: bool = False


class ApiClientWrite(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    kb_ids: list[uuid.UUID] = Field(min_length=1)


class ApiClientRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    kb_ids: list[uuid.UUID]
    created_at: datetime
    revoked_at: datetime | None = None


class ApiClientWithKey(ApiClientRead):
    key: str


class TokenEvent(BaseModel):
    type: Literal["token"]
    delta: str


class SourcesEvent(BaseModel):
    type: Literal["sources"]
    sources: list[SourceRead]


class DoneEvent(BaseModel):
    type: Literal["done"]
    answer: RagAnswerRead


class StreamErrorEvent(BaseModel):
    type: Literal["error"]
    code: str
    message: str


__all__ = [
    "ApiClientRead",
    "ApiClientWithKey",
    "ApiClientWrite",
    "ConversationPage",
    "ConversationRead",
    "ConversationWrite",
    "DoneEvent",
    "MessagePage",
    "MessageRead",
    "PublicSessionRead",
    "RagAnswerRead",
    "RagQueryRequest",
    "SourcesEvent",
    "SourceRead",
    "StreamErrorEvent",
    "TokenEvent",
]
