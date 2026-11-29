"""Public framework-free facade for page-aware document chunking."""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from rag.chunking import split_document
from rag.domain.chunking import Chunk, ChunkConfig, ChunkSource


def chunk_version(
    *, version_id: UUID, pages: Sequence[ChunkSource], config: ChunkConfig
) -> tuple[Chunk, ...]:
    """Split the normalized pages of one version into retrievable units."""
    return split_document(version_id=version_id, pages=pages, config=config)


__all__ = ["chunk_version"]
