from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.db.enums import KBAccessLevel


class KnowledgeBaseRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    access_level: KBAccessLevel
    document_count: int = Field(default=0, ge=0)
    created_at: datetime


class KnowledgeBaseWrite(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    description: str | None = None
    access_level: KBAccessLevel
