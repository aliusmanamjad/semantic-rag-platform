"""Unit coverage for the rerank score floor."""

from __future__ import annotations

import uuid

from app.services.reranker_provider import select_reranked
from rag.domain.retrieval import RetrievedChunk


def _chunk() -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        version_id=uuid.uuid4(),
        document_name="doc.pdf",
        page=1,
        text="text",
        score=0.9,
    )


def test_select_reranked_orders_by_score_and_applies_floor() -> None:
    first, second, third = _chunk(), _chunk(), _chunk()

    selected = select_reranked([first, second, third], [1.5, -2.0, 0.2], top_n=5, min_score=0.0)

    assert selected == (first, third)


def test_select_reranked_applies_top_n() -> None:
    first, second = _chunk(), _chunk()

    assert select_reranked([first, second], [0.1, 0.9], top_n=1, min_score=0.0) == (second,)
    assert select_reranked([], [], top_n=5, min_score=0.0) == ()
