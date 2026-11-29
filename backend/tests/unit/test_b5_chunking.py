"""Unit tests for framework-free page-aware chunking (B5)."""

from __future__ import annotations

import uuid

import pytest

from rag.domain.chunking import ChunkConfig, ChunkSource
from rag.domain.errors import ValidationError
from rag.services import chunk_version

pytestmark = pytest.mark.unit

CONFIG = ChunkConfig(size=20, overlap=5, separators=("\n\n", "\n", ". ", " "))
VERSION_ID = uuid.UUID("11111111-2222-3333-4444-555555555555")


def _text() -> str:
    return "Alpha beta gamma delta. Epsilon zeta eta theta. Iota kappa lambda mu."


def _overlap(first: str, second: str) -> int:
    sizes = (size for size in range(len(first) + 1) if first[-size:] == second[:size])
    return max(sizes, default=0)


def test_chunking_is_deterministic_bounded_and_sequenced() -> None:
    pages = (ChunkSource(1, _text()),)
    first = chunk_version(version_id=VERSION_ID, pages=pages, config=CONFIG)
    second = chunk_version(version_id=VERSION_ID, pages=pages, config=CONFIG)

    assert first == second
    assert len(first) > 1
    assert [chunk.seq for chunk in first] == list(range(len(first)))
    assert all(0 < len(chunk.text) <= CONFIG.size for chunk in first)
    assert all(chunk.version_id == VERSION_ID for chunk in first)
    assert all(chunk.page_start == chunk.page_end == 1 for chunk in first)


def test_overlap_is_configured_and_text_is_covered() -> None:
    chunks = chunk_version(version_id=VERSION_ID, pages=(ChunkSource(1, _text()),), config=CONFIG)

    overlaps = [
        _overlap(left.text, right.text) for left, right in zip(chunks, chunks[1:], strict=False)
    ]
    assert all(value <= CONFIG.overlap for value in overlaps)
    assert any(value > 0 for value in overlaps)
    assert chunks[0].text.startswith("Alpha")
    assert chunks[-1].text.endswith("mu.")


def test_page_boundaries_are_mapped_from_character_offsets() -> None:
    config = ChunkConfig(size=80, overlap=10, separators=("\n\n", "\n", ". ", " "))
    pages = (
        ChunkSource(1, "Page one reports token alpha. " * 2),
        ChunkSource(2, "Page two reports token beta. " * 2),
        ChunkSource(3, "Short tail"),
    )
    chunks = chunk_version(version_id=VERSION_ID, pages=pages, config=config)
    no_overlap = chunk_version(
        version_id=VERSION_ID,
        pages=pages,
        config=ChunkConfig(size=80, overlap=0, separators=config.separators),
    )

    assert len(chunks) > 1
    assert any(chunk.page_start == 1 and chunk.page_end >= 2 for chunk in chunks)
    assert max(chunk.page_end for chunk in chunks) == 3
    assert any(chunk.page_start == 2 for chunk in no_overlap)
    assert all(chunk.page_start <= chunk.page_end for chunk in chunks)


def test_empty_pages_are_skipped() -> None:
    chunks = chunk_version(
        version_id=VERSION_ID,
        pages=(ChunkSource(1, "  \n "), ChunkSource(2, "Only this has content.")),
        config=CONFIG,
    )

    assert chunks
    assert all(chunk.page_start == chunk.page_end == 2 for chunk in chunks)


def test_no_text_is_a_validation_error() -> None:
    with pytest.raises(ValidationError):
        chunk_version(version_id=VERSION_ID, pages=(ChunkSource(1, ""),), config=CONFIG)


@pytest.mark.parametrize(
    "config",
    (
        ChunkConfig(size=0, overlap=0, separators=(" ",)),
        ChunkConfig(size=20, overlap=20, separators=(" ",)),
        ChunkConfig(size=20, overlap=5, separators=()),
    ),
)
def test_invalid_config_is_rejected(config: ChunkConfig) -> None:
    with pytest.raises(ValidationError):
        chunk_version(version_id=VERSION_ID, pages=(ChunkSource(1, "text"),), config=config)


def test_settings_decode_configured_separators(test_settings) -> None:
    custom = test_settings.model_copy(update={"chunk_separators": r"\n|. |\s"})

    assert test_settings.chunk_config.separators == ("\n\n", "\n", ". ", " ")
    assert custom.chunk_config.separators == ("\n", ". ", " ")
    assert custom.chunk_config.size == test_settings.chunk_size_chars
