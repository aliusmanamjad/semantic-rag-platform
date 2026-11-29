"""Framework-free value objects for provider-independent embeddings."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class EmbeddingConfig:
    """Embedding parameters supplied by configuration, never hard-coded."""

    model_id: str
    dimension: int
    batch_size: int
    device: str
    query_prefix: str
    passage_prefix: str


@dataclass(frozen=True, slots=True)
class EmbeddableChunk:
    """A stored chunk selected for embedding."""

    chunk_id: UUID
    text: str


@dataclass(frozen=True, slots=True)
class EmbeddedChunk:
    """A validated vector ready to persist for one stored chunk."""

    chunk_id: UUID
    model_id: str
    vector: tuple[float, ...]


__all__ = ["EmbeddableChunk", "EmbeddedChunk", "EmbeddingConfig"]
