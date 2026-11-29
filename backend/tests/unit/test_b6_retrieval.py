"""Unit tests for framework-free retrieval ranking (B6)."""

from __future__ import annotations

import uuid

import pytest

from rag.domain.errors import ValidationError
from rag.domain.retrieval import RetrievalCandidate, RetrievalConfig
from rag.services import rank_retrieval_candidates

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
