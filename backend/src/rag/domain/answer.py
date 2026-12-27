"""Framework-free value objects for grounded answers and chat turns."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from uuid import UUID


class EvidenceLevel(StrEnum):
    GROUNDED = "GROUNDED"
    UNCERTAIN = "UNCERTAIN"
    NO_EVIDENCE = "NO_EVIDENCE"


class ConfidenceLevel(StrEnum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class ChatRole(StrEnum):
    USER = "user"
    ASSISTANT = "assistant"


class RagEventType(StrEnum):
    TOKEN = "token"
    SOURCES = "sources"
    DONE = "done"
    ERROR = "error"


@dataclass(frozen=True, slots=True)
class ChatTurn:
    role: ChatRole
    content: str


@dataclass(frozen=True, slots=True)
class AnswerSource:
    document_name: str
    page: int
    chunk_id: UUID
    score: float


@dataclass(frozen=True, slots=True)
class RagAnswer:
    answer: str
    sources: tuple[AnswerSource, ...]
    evidence_level: EvidenceLevel
    confidence: ConfidenceLevel
    retrieval_meta: dict[str, object] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class RagEvent:
    type: RagEventType
    delta: str = ""
    sources: tuple[AnswerSource, ...] = ()
    answer: RagAnswer | None = None
    code: str = ""
    message: str = ""


@dataclass(frozen=True, slots=True)
class AnswerConfig:
    """Prompt text and generation limits supplied by configuration."""

    answer_prompt: str
    no_answer_prompt: str
    rewrite_prompt: str
    context_max_chars: int
    history_turns: int
    rewrite_enabled: bool
    strict_citations: bool = True
    citation_support_threshold: float = 0.3
    critique_enabled: bool = False
    critique_prompt: str = ""
    review_max_loops: int = 1


__all__ = [
    "AnswerConfig",
    "AnswerSource",
    "ChatRole",
    "ChatTurn",
    "ConfidenceLevel",
    "EvidenceLevel",
    "RagAnswer",
    "RagEvent",
    "RagEventType",
]
