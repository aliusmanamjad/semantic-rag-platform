from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.db.enums import DecisionOutcome, DuplicateLevel, DuplicateStatus


class DuplicateCandidateRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    source_version_id: uuid.UUID
    matched_version_id: uuid.UUID
    source_document_id: uuid.UUID | None = None
    matched_document_id: uuid.UUID | None = None
    source_title: str | None = None
    matched_title: str | None = None
    source_url: str | None = None
    matched_url: str | None = None
    level: DuplicateLevel
    score: float = Field(ge=0, le=1)
    status: DuplicateStatus
    created_at: datetime


class DuplicatePage(BaseModel):
    items: list[DuplicateCandidateRead]
    total: int = Field(ge=0)
    limit: int
    offset: int


class DuplicateDecisionRequest(BaseModel):
    outcome: DecisionOutcome
    note: str | None = None
