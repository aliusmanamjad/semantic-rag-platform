"""Framework-free value objects for page-aware document chunking."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True, slots=True)
class ChunkConfig:
    """Chunking parameters supplied by configuration, never hard-coded."""

    size: int
    overlap: int
    separators: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class ChunkSource:
    """One normalized page passed to the splitter with its original page number."""

    page_no: int
    text: str


@dataclass(frozen=True, slots=True)
class Chunk:
    """A retrievable unit with deterministic sequence and page provenance."""

    version_id: UUID
    seq: int
    text: str
    page_start: int
    page_end: int


__all__ = ["Chunk", "ChunkConfig", "ChunkSource"]
