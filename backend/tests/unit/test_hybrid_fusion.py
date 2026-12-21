"""Unit coverage for reciprocal rank fusion of dense and keyword retrieval."""

from __future__ import annotations

import uuid

import pytest

from rag.domain.errors import ValidationError
from rag.domain.retrieval import RetrievalCandidate, RetrievedChunk
from rag.services import fuse_retrieval_channels

_A, _B, _C = uuid.UUID(int=1), uuid.UUID(int=2), uuid.UUID(int=3)


def _chunk(chunk_id: uuid.UUID) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=chunk_id,
        document_id=uuid.uuid4(),
        version_id=uuid.uuid4(),
        document_name="doc.pdf",
        page=1,
        text=f"text {chunk_id}",
        score=0.9,
    )


def _candidate(chunk_id: uuid.UUID) -> RetrievalCandidate:
    return RetrievalCandidate(
        chunk_id=chunk_id,
        document_id=uuid.uuid4(),
        version_id=uuid.uuid4(),
        document_name="doc.pdf",
        page=1,
        text=f"text {chunk_id}",
        score=0.5,
        kb_id=uuid.uuid4(),
    )


def test_rrf_rewards_chunks_found_by_both_channels() -> None:
    fused = fuse_retrieval_channels(
        dense=[_chunk(_A), _chunk(_B)],
        keyword=[_candidate(_C), _candidate(_A)],
        limit=5,
    )

    # A is rank 1 dense and rank 2 keyword; C only rank 1 keyword; B only rank 2 dense.
    assert [item.chunk_id for item in fused] == [_A, _C, _B]


def test_rrf_deduplicates_and_keeps_dense_metadata() -> None:
    dense_chunk = _chunk(_A)
    fused = fuse_retrieval_channels(dense=[dense_chunk], keyword=[_candidate(_A)], limit=5)

    assert fused == (dense_chunk,)


def test_rrf_applies_the_limit_and_handles_empty_lists() -> None:
    assert fuse_retrieval_channels(dense=[], keyword=[], limit=5) == ()
    limited = fuse_retrieval_channels(
        dense=[_chunk(_A), _chunk(_B)], keyword=[_candidate(_C)], limit=2
    )
    assert len(limited) == 2
    with pytest.raises(ValidationError):
        fuse_retrieval_channels(dense=[], keyword=[], limit=0)
