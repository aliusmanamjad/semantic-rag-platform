"""Public framework-free facade for ranking SQL-filtered retrieval hits."""

from __future__ import annotations

from collections.abc import Sequence

from rag.domain.retrieval import RetrievalCandidate, RetrievalConfig, RetrievedChunk
from rag.retrieval import rank_candidates as _rank_candidates


def rank_retrieval_candidates(
    *, candidates: Sequence[RetrievalCandidate], config: RetrievalConfig
) -> tuple[RetrievedChunk, ...]:
    """Apply threshold and top_k to candidates supplied by the app adapter."""
    return _rank_candidates(candidates=candidates, config=config)


__all__ = ["rank_retrieval_candidates"]
