"""Framework-free value objects for filtered similarity retrieval."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class RetrievalConfig:
    """Retrieval parameters supplied by configuration, never hard-coded."""

    top_k: int
    min_score: float
    ef_search: int
    context_max_chars: int


@dataclass(frozen=True, slots=True)
class RetrievalRequest:
    """Caller intent plus authorizations already resolved by `app`."""

    question: str
    allowed_kb_ids: tuple[UUID, ...]
    kb_id: UUID | None = None
    document_id: UUID | None = None


@dataclass(frozen=True, slots=True)
class RetrievalCandidate:
    """One SQL-filtered vector hit before thresholding and ranking."""

    chunk_id: UUID
    document_id: UUID
    version_id: UUID
    document_name: str
    page: int
    text: str
    score: float
    kb_id: UUID


@dataclass(frozen=True, slots=True)
class RetrievedChunk:
    """A validated retrieval result with source provenance."""

    chunk_id: UUID
    document_id: UUID
    version_id: UUID
    document_name: str
    page: int
    text: str
    score: float


__all__ = [
    "RetrievalCandidate",
    "RetrievalConfig",
    "RetrievedChunk",
    "RetrievalRequest",
]
