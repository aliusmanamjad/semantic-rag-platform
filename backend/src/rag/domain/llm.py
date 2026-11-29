"""Framework-free value objects for swappable LLM providers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True, slots=True)
class LlmMessage:
    role: Literal["system", "user", "assistant"]
    content: str


@dataclass(frozen=True, slots=True)
class LlmConfig:
    model_id: str
    temperature: float
    max_tokens: int


__all__ = ["LlmConfig", "LlmMessage"]
