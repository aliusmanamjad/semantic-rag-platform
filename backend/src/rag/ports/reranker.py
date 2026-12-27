"""Port for swappable cross-encoder rerankers."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from rag.domain.retrieval import RetrievedChunk


class Reranker(Protocol):
    """Re-score retrieved chunks against the question and keep the best ones."""

    def rerank(
        self, question: str, chunks: Sequence[RetrievedChunk], top_n: int
    ) -> tuple[RetrievedChunk, ...]:
        """Return at most `top_n` chunks ordered by relevance to the question."""
        ...
