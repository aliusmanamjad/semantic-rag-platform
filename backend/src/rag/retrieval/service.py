"""Deterministic thresholding, hybrid fusion and ranking of pre-filtered hits."""

from __future__ import annotations

import re
from collections.abc import Sequence
from uuid import UUID

from rag.domain.errors import ValidationError
from rag.domain.retrieval import RetrievalCandidate, RetrievalConfig, RetrievedChunk

_RRF_K = 60
_WORD = re.compile(r"[a-z0-9]+")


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
    return fuse_many(lists=(dense, _as_chunks(keyword)), limit=limit)


def fuse_many(
    *, lists: Sequence[Sequence[RetrievedChunk]], limit: int
) -> tuple[RetrievedChunk, ...]:
    """Merge any number of ranked lists with reciprocal rank fusion."""
    if limit <= 0:
        raise ValidationError("The fusion limit must be positive.")
    scores: dict[UUID, float] = {}
    best: dict[UUID, RetrievedChunk] = {}
    for ranked in lists:
        for rank, item in enumerate(ranked, start=1):
            scores[item.chunk_id] = scores.get(item.chunk_id, 0.0) + 1.0 / (_RRF_K + rank)
            best.setdefault(item.chunk_id, item)
    ordered = sorted(best.values(), key=lambda item: (-scores[item.chunk_id], str(item.chunk_id)))
    return tuple(ordered[:limit])


def collapse_near_duplicates(
    *, items: Sequence[RetrievedChunk], threshold: float, shingle_words: int = 5
) -> tuple[RetrievedChunk, ...]:
    """Keep the highest-ranked copy of chunks whose wording is near-identical.

    Older regulation versions and drafts duplicate the active document almost
    word for word; without collapsing they occupy most of the candidate list.
    """
    if not 0 <= threshold <= 1 or shingle_words <= 0:
        raise ValidationError("The near-duplicate settings are invalid.")
    kept: list[RetrievedChunk] = []
    signatures: list[frozenset[str]] = []
    for item in items:
        signature = _shingles(item.text, shingle_words)
        if any(_jaccard(signature, other) >= threshold for other in signatures):
            continue
        kept.append(item)
        signatures.append(signature)
    return tuple(kept)


def _shingles(text: str, size: int) -> frozenset[str]:
    words = _WORD.findall(text.lower())
    if len(words) < size:
        return frozenset(words)
    return frozenset(
        " ".join(words[index : index + size]) for index in range(len(words) - size + 1)
    )


def _jaccard(left: frozenset[str], right: frozenset[str]) -> float:
    union = left | right
    if not union:
        return 0.0
    return len(left & right) / len(union)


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


__all__ = ["collapse_near_duplicates", "fuse_candidates", "fuse_many", "rank_candidates"]
