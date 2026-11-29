"""Deterministic recursive character splitting with a character-to-page map."""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from rag.domain.chunking import Chunk, ChunkConfig, ChunkSource
from rag.domain.errors import ValidationError

Span = tuple[int, int]
PageSpan = tuple[int, int, int]


def split_document(
    *, version_id: UUID, pages: Sequence[ChunkSource], config: ChunkConfig
) -> tuple[Chunk, ...]:
    """Split normalized pages into bounded chunks with exact page boundaries."""
    _validate(config)
    sources = tuple(page for page in pages if page.text.strip())
    if not sources:
        raise ValidationError("There is no normalized text to chunk.")
    joiner = config.separators[0]
    text = joiner.join(page.text for page in sources)
    page_spans = _page_spans(sources, len(joiner))
    windows = _pack(_segments(text, config), config)
    chunks: list[Chunk] = []
    for window in windows:
        trimmed = _trim(window, text)
        if trimmed is None:
            continue
        start, end = trimmed
        chunks.append(
            Chunk(
                version_id=version_id,
                seq=len(chunks),
                text=text[start:end],
                page_start=_page_at(start, page_spans),
                page_end=_page_at(end - 1, page_spans),
            )
        )
    return tuple(chunks)


def _validate(config: ChunkConfig) -> None:
    if config.size <= 0 or config.overlap < 0 or config.overlap >= config.size:
        raise ValidationError("Chunk size must be positive and overlap smaller than size.")
    if not config.separators or any(not separator for separator in config.separators):
        raise ValidationError("Chunk separators must be a non-empty ordered list.")


def _page_spans(sources: tuple[ChunkSource, ...], joiner_len: int) -> tuple[PageSpan, ...]:
    spans: list[PageSpan] = []
    offset = 0
    for page in sources:
        spans.append((offset, offset + len(page.text), page.page_no))
        offset += len(page.text) + joiner_len
    return tuple(spans)


def _page_at(position: int, spans: tuple[PageSpan, ...]) -> int:
    for start, end, page_no in spans:
        if position < end:
            return page_no
        if position < start:
            return page_no
    return spans[-1][2]


def _segments(text: str, config: ChunkConfig) -> tuple[Span, ...]:
    return _recurse(text, 0, len(text), config.separators, config.size)


def _recurse(
    text: str, start: int, end: int, separators: tuple[str, ...], size: int
) -> tuple[Span, ...]:
    if end - start <= size:
        return ((start, end),)
    for index, separator in enumerate(separators):
        if not separator or text.find(separator, start, end) < 0:
            continue
        pieces: list[Span] = []
        cursor = start
        while cursor < end:
            found = text.find(separator, cursor, end)
            piece_end = end if found < 0 else found + len(separator)
            pieces.extend(_recurse(text, cursor, piece_end, separators[index + 1 :], size))
            cursor = piece_end
        return tuple(pieces)
    return tuple((at, min(at + size, end)) for at in range(start, end, size))


def _pack(segments: tuple[Span, ...], config: ChunkConfig) -> tuple[Span, ...]:
    if not segments:
        return ()
    windows: list[Span] = []
    start = segments[0][0]
    for index, (_segment_start, segment_end) in enumerate(segments):
        if segment_end - start > config.size:
            previous_end = segments[index - 1][1]
            windows.append((start, previous_end))
            overlap_start = max(previous_end - config.overlap, start + 1)
            start = max(overlap_start, segment_end - config.size)
        # Each atomic segment fits in `size`, so `start <= segment_start` here.
    windows.append((start, segments[-1][1]))
    return _merge_tail(windows, config.size)


def _merge_tail(windows: list[Span], size: int) -> tuple[Span, ...]:
    if len(windows) < 2:
        return tuple(windows)
    last_start, last_end = windows[-1]
    previous_start, _previous_end = windows[-2]
    if last_end - last_start < size // 4 and last_end - previous_start <= size:
        return (*windows[:-2], (previous_start, last_end))
    return tuple(windows)


def _trim(window: Span, text: str) -> Span | None:
    start, end = window
    while start < end and text[start].isspace():
        start += 1
    while end > start and text[end - 1].isspace():
        end -= 1
    return (start, end) if start < end else None


__all__ = ["split_document"]
