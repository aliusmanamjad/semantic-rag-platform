from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.db.enums import UserRole
from app.schemas.auth import UserRead


class AuditLogRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    actor_user_id: uuid.UUID | None = None
    action: str
    target: str = Field(validation_alias="target_type", serialization_alias="target")
    created_at: datetime


class AuditLogPage(BaseModel):
    items: list[AuditLogRead]
    total: int = Field(ge=0)
    limit: int
    offset: int


class AdminStats(BaseModel):
    documents_total: int = Field(ge=0)
    documents_indexed: int = Field(ge=0)
    documents_pending: int = Field(ge=0)
    ocr_required: int = Field(ge=0)
    duplicate_candidates: int = Field(ge=0)
    failed_jobs: int = Field(ge=0)
    chunks: int = Field(ge=0)
    embeddings: int = Field(ge=0)
    recent_activity: list[AuditLogRead] = Field(default_factory=list)


class UserPage(BaseModel):
    items: list[UserRead]
    total: int = Field(ge=0)
    limit: int
    offset: int


class UserPatch(BaseModel):
    role: UserRole | None = None
    is_active: bool | None = None
