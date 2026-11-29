"""Deterministic thresholding and ranking of pre-filtered vector hits."""

from __future__ import annotations

from collections.abc import Sequence

from rag.domain.errors import ValidationError
from rag.domain.retrieval import RetrievalCandidate, RetrievalConfig, RetrievedChunk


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


__all__ = ["rank_candidates"]
