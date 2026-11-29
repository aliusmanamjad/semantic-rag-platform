"""Batched, validated embedding of stored chunks (no I/O or framework imports)."""

from __future__ import annotations

from collections.abc import Iterator, Sequence

from rag.domain.embedding import (
    EmbeddableChunk,
    EmbeddedChunk,
    EmbeddingConfig,
)
from rag.domain.errors import ProcessingError, ValidationError
from rag.ports.embedding import EmbeddingProvider


def embed_chunks(
    *, chunks: Sequence[EmbeddableChunk], provider: EmbeddingProvider, config: EmbeddingConfig
) -> tuple[EmbeddedChunk, ...]:
    """Embed all chunks in configured batches and validate every vector."""
    return tuple(
        vector
        for batch in iter_embedded_batches(chunks=chunks, provider=provider, config=config)
        for vector in batch
    )


def iter_embedded_batches(
    *, chunks: Sequence[EmbeddableChunk], provider: EmbeddingProvider, config: EmbeddingConfig
) -> Iterator[tuple[EmbeddedChunk, ...]]:
    """Yield validated vectors one configured batch at a time for resumable writes."""
    _validate(config, provider)
    if not chunks:
        raise ProcessingError("There are no chunks to embed.")
    for start in range(0, len(chunks), config.batch_size):
        batch = chunks[start : start + config.batch_size]
        texts = tuple(chunk.text for chunk in batch)
        vectors = provider.embed_passages(texts)
        if len(vectors) != len(batch):
            raise ProcessingError("The embedding provider returned the wrong batch size.")
        yield tuple(
            _embedded(chunk, vector, config) for chunk, vector in zip(batch, vectors, strict=True)
        )


def _embedded(
    chunk: EmbeddableChunk, vector: tuple[float, ...], config: EmbeddingConfig
) -> EmbeddedChunk:
    if len(vector) != config.dimension:
        raise ProcessingError("The embedding provider returned the wrong dimension.")
    return EmbeddedChunk(chunk_id=chunk.chunk_id, model_id=config.model_id, vector=vector)


def _validate(config: EmbeddingConfig, provider: EmbeddingProvider) -> None:
    if not config.model_id or config.dimension <= 0 or config.batch_size <= 0:
        raise ValidationError("Embedding model, dimension and batch size must be configured.")
    if provider.model_id != config.model_id or provider.dimension != config.dimension:
        raise ValidationError("The embedding provider does not match the configured model.")


__all__ = ["embed_chunks", "iter_embedded_batches"]
