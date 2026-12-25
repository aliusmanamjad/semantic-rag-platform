"""Unit tests for framework-free retrieval ranking (B6)."""

from __future__ import annotations

import uuid

import pytest

from rag.domain.errors import ValidationError
from rag.domain.retrieval import RetrievalCandidate, RetrievalConfig, RetrievedChunk
from rag.services import (
    collapse_duplicate_chunks,
    fuse_retrieval_lists,
    rank_retrieval_candidates,
)

pytestmark = pytest.mark.unit

CONFIG = RetrievalConfig(top_k=2, min_score=0.5, ef_search=64, context_max_chars=1000)
KB_ID = uuid.uuid4()
DOCUMENT_ID = uuid.uuid4()
VERSION_ID = uuid.uuid4()


def _candidate(chunk_id: uuid.UUID, score: float) -> RetrievalCandidate:
    return RetrievalCandidate(
        chunk_id=chunk_id,
        document_id=DOCUMENT_ID,
        version_id=VERSION_ID,
        document_name="Policy",
        page=1,
        text="alpha passage",
        score=score,
        kb_id=KB_ID,
    )


def test_threshold_top_k_and_deterministic_tie_break() -> None:
    first = uuid.UUID("00000000-0000-0000-0000-000000000001")
    second = uuid.UUID("00000000-0000-0000-0000-000000000002")
    candidates = (
        _candidate(second, 0.9),
        _candidate(first, 0.9),
        _candidate(uuid.uuid4(), 0.4),
        _candidate(uuid.uuid4(), 0.8),
    )

    results = rank_retrieval_candidates(candidates=candidates, config=CONFIG)

    assert [result.chunk_id for result in results] == [first, second]
    assert all(result.score == 0.9 for result in results)
    assert all(result.page == 1 for result in results)


def test_no_evidence_returns_empty_result() -> None:
    candidates = (_candidate(uuid.uuid4(), 0.1), _candidate(uuid.uuid4(), 0.49))
    assert rank_retrieval_candidates(candidates=candidates, config=CONFIG) == ()


def _chunk(chunk_id: uuid.UUID, text: str, score: float = 0.5) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=chunk_id,
        document_id=DOCUMENT_ID,
        version_id=VERSION_ID,
        document_name="Regulations",
        page=1,
        text=text,
        score=score,
    )


def test_fuse_many_prefers_chunks_found_by_several_lists() -> None:
    shared = uuid.UUID("00000000-0000-0000-0000-00000000000a")
    only_first = uuid.UUID("00000000-0000-0000-0000-00000000000b")
    only_second = uuid.UUID("00000000-0000-0000-0000-00000000000c")
    first = (_chunk(shared, "sun shade"), _chunk(only_first, "pergola"))
    second = (_chunk(shared, "sun shade"), _chunk(only_second, "canopy"))

    fused = fuse_retrieval_lists(lists=(first, second), limit=2)

    assert fused[0].chunk_id == shared
    assert len(fused) == 2


def test_fuse_many_rejects_a_non_positive_limit() -> None:
    with pytest.raises(ValidationError):
        fuse_retrieval_lists(lists=(), limit=0)


def test_collapse_near_duplicates_keeps_the_best_ranked_copy() -> None:
    words = " ".join(f"w{index}" for index in range(40))
    best = _chunk(uuid.uuid4(), f"sun shade rule {words}", score=0.9)
    copy = _chunk(uuid.uuid4(), f"sun shade rule {words}", score=0.8)
    distinct = _chunk(uuid.uuid4(), "parking requirement for apartment buildings", score=0.7)

    collapsed = collapse_duplicate_chunks(
        items=(best, copy, distinct), threshold=0.85, shingle_words=5
    )

    assert [item.chunk_id for item in collapsed] == [best.chunk_id, distinct.chunk_id]


def test_collapse_near_duplicates_rejects_invalid_settings() -> None:
    with pytest.raises(ValidationError):
        collapse_duplicate_chunks(items=(), threshold=1.5, shingle_words=5)


@pytest.mark.parametrize(
    "config",
    (
        RetrievalConfig(top_k=0, min_score=0.5, ef_search=64, context_max_chars=1000),
        RetrievalConfig(top_k=2, min_score=1.5, ef_search=64, context_max_chars=1000),
        RetrievalConfig(top_k=2, min_score=0.5, ef_search=0, context_max_chars=1000),
    ),
)
def test_invalid_config_is_rejected(config: RetrievalConfig) -> None:
    with pytest.raises(ValidationError):
        rank_retrieval_candidates(candidates=(), config=config)
