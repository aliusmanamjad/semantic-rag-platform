from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.db.enums import UserRole
from app.schemas.auth import UserRead


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor_user_id: uuid.UUID | None = None
    action: str
    target: str = Field(validation_alias="target_type", serialization_alias="target")
    target_id: uuid.UUID | None = None
    created_at: datetime


class AuditLogPage(BaseModel):
    items: list[AuditLogRead]
    total: int = Field(ge=0)
    limit: int
    offset: int


class QueriedDocument(BaseModel):
    document_name: str
    citations: int = Field(ge=0)


class ConfigSummary(BaseModel):
    """Active, read-only RAG configuration (no secrets)."""

    embedding_model: str
    embedding_dim: int = Field(gt=0)
    chunk_size_chars: int = Field(gt=0)
    chunk_overlap_chars: int = Field(ge=0)
    retrieval_top_k: int = Field(gt=0)
    retrieval_min_score: float = Field(ge=0, le=1)
    llm_provider: str
    llm_model: str


class ConfigPatch(BaseModel):
    """Writable RAG configuration subset (admin only).

    Only runtime-safe parameters can be overridden. Embedding model and
    dimension are intentionally excluded: they are baked into the vector column
    type at import time and require a migration plus a full reprocessing run.
    """

    chunk_size_chars: int | None = Field(default=None, gt=0)
    chunk_overlap_chars: int | None = Field(default=None, ge=0)
    retrieval_top_k: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _validate_overlap_smaller_than_size(self) -> ConfigPatch:
        size = self.chunk_size_chars
        overlap = self.chunk_overlap_chars
        if size is not None and overlap is not None and overlap >= size:
            raise ValueError("chunk_overlap_chars must be smaller than chunk_size_chars")
        return self


class AdminStats(BaseModel):
    documents_total: int = Field(ge=0)
    documents_indexed: int = Field(ge=0)
    documents_pending: int = Field(ge=0)
    ocr_required: int = Field(ge=0)
    duplicate_candidates: int = Field(ge=0)
    failed_jobs: int = Field(ge=0)
    chunks: int = Field(ge=0)
    embeddings: int = Field(ge=0)
    conversations_total: int = Field(ge=0)
    conversations_active: int = Field(ge=0)
    chat_users: int = Field(ge=0)
    messages_total: int = Field(ge=0)
    assistant_messages: int = Field(ge=0)
    incomplete_messages: int = Field(ge=0)
    answers_with_sources: int = Field(ge=0)
    average_latency_ms: int | None = None
    average_first_token_ms: int | None = None
    top_documents: list[QueriedDocument] = Field(default_factory=list)
    recent_activity: list[AuditLogRead] = Field(default_factory=list)


class UserPage(BaseModel):
    items: list[UserRead]
    total: int = Field(ge=0)
    limit: int
    offset: int


class UserPatch(BaseModel):
    role: UserRole | None = None
    is_active: bool | None = None


class UserKbAccessRead(BaseModel):
    user_id: uuid.UUID
    kb_ids: list[uuid.UUID]


class UserKbAccessWrite(BaseModel):
    kb_ids: list[uuid.UUID] = Field(default_factory=list)
