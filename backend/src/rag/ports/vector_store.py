"""Port for swappable vector storage and filtered search."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol
from uuid import UUID

from rag.domain.embedding import EmbeddedChunk
from rag.domain.retrieval import RetrievalCandidate, RetrievalConfig, RetrievalRequest


class VectorStore(Protocol):
    """Persist vectors for a version and return already SQL-filtered hits."""

    def clear_other_models(self, version_id: UUID, model_id: str) -> None:
        """Remove vectors produced by any other model for one version."""
        ...

    def upsert(self, version_id: UUID, vectors: Sequence[EmbeddedChunk]) -> int:
        """Insert missing vectors for one version; return the newly stored count."""
        ...

    def search(
        self,
        query_vector: tuple[float, ...],
        request: RetrievalRequest,
        config: RetrievalConfig,
    ) -> tuple[RetrievalCandidate, ...]:
        """Return candidates filtered by access, active version and status."""
        ...

    def search_keyword(
        self,
        question: str,
        request: RetrievalRequest,
        config: RetrievalConfig,
    ) -> tuple[RetrievalCandidate, ...]:
        """Return lexical (full-text) candidates with the same SQL filters."""
        ...
