"""Temporary UAT identity, transcript and verdict boundary models."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

Verdict = Literal["approved", "disapproved"]


class UatIdentityWrite(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    contact: str = Field(min_length=1, max_length=200)

    @field_validator("name", "contact")
    @classmethod
    def trimmed(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("This field is required.")
        return cleaned


class UatIdentityRead(BaseModel):
    name: str
    contact: str
    registered_at: datetime


class UatFeedbackWrite(BaseModel):
    message_ref: str = Field(min_length=1, max_length=64)
    verdict: Verdict
    comment: str | None = Field(default=None, max_length=2_000)

    @field_validator("comment")
    @classmethod
    def trimmed_comment(cls, value: str | None) -> str | None:
        cleaned = value.strip() if value is not None else None
        return cleaned or None


class UatTurnRead(BaseModel):
    id: uuid.UUID
    message_ref: str
    question: str
    answer: str
    verdict: Verdict | None = None
    comment: str | None = None
    confidence: str | None = None
    evidence_level: str | None = None
    sources: list[dict[str, object]] | None = None
    execution_trace: dict[str, object] | None = None
    created_at: datetime
    feedback_at: datetime | None = None


class UatParticipantRead(BaseModel):
    name: str
    contact: str
    question_count: int = Field(ge=0)
    feedback_count: int = Field(ge=0)
    approved_count: int = Field(ge=0)
    disapproved_count: int = Field(ge=0)
    turns: list[UatTurnRead]


class UatParticipantsPage(BaseModel):
    items: list[UatParticipantRead]
    total: int = Field(ge=0)
    limit: int
    offset: int


__all__ = [
    "UatFeedbackWrite",
    "UatIdentityRead",
    "UatIdentityWrite",
    "UatParticipantRead",
    "UatParticipantsPage",
    "UatTurnRead",
]
