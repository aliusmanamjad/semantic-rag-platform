"""Public framework-free facade for ranking SQL-filtered retrieval hits."""

from __future__ import annotations

from collections.abc import Sequence

from rag.domain.retrieval import RetrievalCandidate, RetrievalConfig, RetrievedChunk
from rag.retrieval import rank_candidates as _rank_candidates
from rag.retrieval.service import fuse_candidates as _fuse_candidates


def rank_retrieval_candidates(
    *, candidates: Sequence[RetrievalCandidate], config: RetrievalConfig
) -> tuple[RetrievedChunk, ...]:
    """Apply threshold and top_k to candidates supplied by the app adapter."""
    return _rank_candidates(candidates=candidates, config=config)


def fuse_retrieval_channels(
    *,
    dense: Sequence[RetrievedChunk],
    keyword: Sequence[RetrievalCandidate],
    limit: int,
) -> tuple[RetrievedChunk, ...]:
    """Merge the dense and keyword rankings with reciprocal rank fusion."""
    return _fuse_candidates(dense=dense, keyword=keyword, limit=limit)


__all__ = ["fuse_retrieval_channels", "rank_retrieval_candidates"]
