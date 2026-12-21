"""Deterministic thresholding, hybrid fusion and ranking of pre-filtered hits."""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from rag.domain.errors import ValidationError
from rag.domain.retrieval import RetrievalCandidate, RetrievalConfig, RetrievedChunk

_RRF_K = 60


def rank_candidates(
    *, candidates: Sequence[RetrievalCandidate], config: RetrievalConfig
) -> tuple[RetrievedChunk, ...]:
    """Apply the score threshold, sort deterministically and cap at top_k."""
    if config.top_k <= 0 or not 0 <= config.min_score <= 1:
        raise ValidationError("Retrieval top_k and min_score are invalid.")
    if config.ef_search <= 0 or config.context_max_chars <= 0:
        raise ValidationError("Retrieval ef_search and context_max_chars must be positive.")
    accepted = [
        RetrievedChunk(
            chunk_id=candidate.chunk_id,
            document_id=candidate.document_id,
            version_id=candidate.version_id,
            document_name=candidate.document_name,
            page=candidate.page,
            text=candidate.text,
            score=candidate.score,
        )
        for candidate in candidates
        if candidate.score >= config.min_score
    ]
    accepted.sort(key=lambda item: (-item.score, str(item.chunk_id)))
    return tuple(accepted[: config.top_k])


def fuse_candidates(
    *,
    dense: Sequence[RetrievedChunk],
    keyword: Sequence[RetrievalCandidate],
    limit: int,
) -> tuple[RetrievedChunk, ...]:
    """Merge dense and lexical rankings with reciprocal rank fusion.

    RRF needs no score calibration between the two channels: each list only
    contributes ``1 / (k + rank)`` per chunk, and dense metadata is preferred
    for chunks found by both.
    """
    if limit <= 0:
        raise ValidationError("The fusion limit must be positive.")
    scores: dict[UUID, float] = {}
    best: dict[UUID, RetrievedChunk] = {}
    for ranked in (dense, _as_chunks(keyword)):
        for rank, item in enumerate(ranked, start=1):
            scores[item.chunk_id] = scores.get(item.chunk_id, 0.0) + 1.0 / (_RRF_K + rank)
            best.setdefault(item.chunk_id, item)
    ordered = sorted(best.values(), key=lambda item: (-scores[item.chunk_id], str(item.chunk_id)))
    return tuple(ordered[:limit])


def _as_chunks(candidates: Sequence[RetrievalCandidate]) -> tuple[RetrievedChunk, ...]:
    return tuple(
        RetrievedChunk(
            chunk_id=candidate.chunk_id,
            document_id=candidate.document_id,
            version_id=candidate.version_id,
            document_name=candidate.document_name,
            page=candidate.page,
            text=candidate.text,
            score=candidate.score,
        )
        for candidate in candidates
    )


__all__ = ["fuse_candidates", "rank_candidates"]
