"""Public framework-free facade for embedding stored chunks."""

from __future__ import annotations

from collections.abc import Iterator, Sequence

from rag.domain.embedding import EmbeddableChunk, EmbeddedChunk, EmbeddingConfig
from rag.embeddings import embed_chunks as _embed_chunks
from rag.embeddings import iter_embedded_batches as _iter_embedded_batches
from rag.ports.embedding import EmbeddingProvider


def embed_document_chunks(
    *, chunks: Sequence[EmbeddableChunk], provider: EmbeddingProvider, config: EmbeddingConfig
) -> tuple[EmbeddedChunk, ...]:
    """Embed one version's chunks with the configured provider."""
    return _embed_chunks(chunks=chunks, provider=provider, config=config)


def iter_embedded_batches(
    *, chunks: Sequence[EmbeddableChunk], provider: EmbeddingProvider, config: EmbeddingConfig
) -> Iterator[tuple[EmbeddedChunk, ...]]:
    """Yield validated batches so an adapter can persist each one independently."""
    yield from _iter_embedded_batches(chunks=chunks, provider=provider, config=config)


__all__ = ["embed_document_chunks", "iter_embedded_batches"]
