"""Pydantic boundary models for the LLM model registry and assignments."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

LlmKind = Literal["local", "cloud"]
LlmRole = Literal["admin", "reviewer", "user", "public", "api"]


class LlmModelRead(BaseModel):
    id: uuid.UUID
    label: str
    kind: LlmKind
    base_url: str
    model: str
    has_api_key: bool
    created_at: datetime
    updated_at: datetime


class LlmModelWrite(BaseModel):
    label: str = Field(min_length=1, max_length=120)
    kind: LlmKind
    model: str = Field(min_length=1, max_length=160)
    base_url: str | None = Field(default=None, max_length=300)
    api_key: str | None = Field(default=None, max_length=500)


class LlmModelPatch(BaseModel):
    label: str | None = Field(default=None, min_length=1, max_length=120)
    kind: LlmKind | None = None
    model: str | None = Field(default=None, min_length=1, max_length=160)
    base_url: str | None = Field(default=None, max_length=300)
    api_key: str | None = Field(default=None, max_length=500)


class LlmAssignmentRead(BaseModel):
    id: uuid.UUID
    llm_model_id: uuid.UUID
    role: LlmRole
    kb_id: uuid.UUID | None = None
    # Exactly one assignment per (role, KB) is active: it answers the chat.
    is_active: bool = True


class LlmAssignmentWrite(BaseModel):
    llm_model_id: uuid.UUID
    role: LlmRole
    kb_id: uuid.UUID | None = None


class LlmAssignmentPatch(BaseModel):
    is_active: bool


__all__ = [
    "LlmAssignmentPatch",
    "LlmAssignmentRead",
    "LlmAssignmentWrite",
    "LlmKind",
    "LlmModelPatch",
    "LlmModelRead",
    "LlmModelWrite",
    "LlmRole",
]
