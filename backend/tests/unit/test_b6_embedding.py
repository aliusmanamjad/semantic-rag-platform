"""Unit tests for framework-free embedding orchestration (B6)."""

from __future__ import annotations

import uuid
from dataclasses import replace

import pytest

from rag.domain.embedding import EmbeddableChunk, EmbeddingConfig
from rag.domain.errors import ProcessingError, ValidationError
from rag.services import embed_document_chunks
from tests.b6_support import FakeEmbeddingProvider

pytestmark = pytest.mark.unit

CONFIG = EmbeddingConfig(
    model_id="test-model",
    dimension=4,
    batch_size=2,
    device="cpu",
    query_prefix="query: ",
    passage_prefix="passage: ",
)


def _chunks(count: int) -> tuple[EmbeddableChunk, ...]:
    words = ("alpha", "beta", "gamma")
    return tuple(
        EmbeddableChunk(chunk_id=uuid.uuid4(), text=f"{words[index]} text")
        for index in range(count)
    )


def test_chunks_are_embedded_in_configured_batches() -> None:
    provider = FakeEmbeddingProvider("test-model", 4)
    chunks = _chunks(3)

    results = embed_document_chunks(chunks=chunks, provider=provider, config=CONFIG)

    assert len(results) == 3
    assert [result.chunk_id for result in results] == [chunk.chunk_id for chunk in chunks]
    assert all(result.model_id == "test-model" for result in results)
    assert all(len(result.vector) == 4 for result in results)
    assert provider.passage_calls == [
        ("alpha text", "beta text"),
        ("gamma text",),
    ]


def test_provider_must_match_configured_model_and_dimension() -> None:
    with pytest.raises(ValidationError):
        embed_document_chunks(
            chunks=_chunks(1),
            provider=FakeEmbeddingProvider("other-model", 4),
            config=CONFIG,
        )
    with pytest.raises(ValidationError):
        embed_document_chunks(
            chunks=_chunks(1),
            provider=FakeEmbeddingProvider("test-model", 8),
            config=CONFIG,
        )


def test_empty_input_and_bad_vector_shape_are_rejected() -> None:
    with pytest.raises(ProcessingError):
        embed_document_chunks(
            chunks=(), provider=FakeEmbeddingProvider("test-model", 4), config=CONFIG
        )

    class ShortProvider(FakeEmbeddingProvider):
        def embed_passages(
            self, texts: tuple[str, ...] | list[str]
        ) -> tuple[tuple[float, ...], ...]:
            return tuple((1.0, 0.0) for _ in texts)

    with pytest.raises(ProcessingError):
        embed_document_chunks(
            chunks=_chunks(1), provider=ShortProvider("test-model", 4), config=CONFIG
        )


def test_invalid_config_is_rejected() -> None:
    bad = replace(CONFIG, batch_size=0)
    with pytest.raises(ValidationError):
        embed_document_chunks(
            chunks=_chunks(1), provider=FakeEmbeddingProvider("test-model", 4), config=bad
        )
