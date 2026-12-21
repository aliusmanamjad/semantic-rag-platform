"""Boundary models for the FAQ repository."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, Field


class FaqRead(BaseModel):
    id: uuid.UUID
    question: str
    answer: str
    sources: list[dict[str, object]] = Field(default_factory=list)
    hit_count: int = Field(ge=1)
    updated_at: datetime


__all__ = ["FaqRead"]
