"""Boundary models for UAT answer feedback."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class FeedbackWrite(BaseModel):
    message_ref: str = Field(min_length=1, max_length=64)
    question: str = Field(min_length=1, max_length=8_000)
    answer: str = Field(min_length=1, max_length=20_000)
    verdict: Literal["approved", "disapproved"]
    comment: str | None = Field(default=None, max_length=2_000)


class FeedbackRead(BaseModel):
    id: uuid.UUID
    message_ref: str
    question: str
    answer: str
    verdict: str
    comment: str | None = None
    actor_user_id: uuid.UUID | None = None
    public_session_id: uuid.UUID | None = None
    created_at: datetime


class FeedbackPage(BaseModel):
    items: list[FeedbackRead]
    total: int = Field(ge=0)
    limit: int
    offset: int


__all__ = ["FeedbackPage", "FeedbackRead", "FeedbackWrite"]
