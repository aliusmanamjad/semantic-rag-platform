"""Incrementally suppress citations that are not in the retrieved source set."""

from __future__ import annotations

import re
from uuid import UUID

_CITATION = re.compile(r"\[([0-9a-fA-F-]{36})\]")
_UUID_CHARS = frozenset("0123456789abcdefABCDEF-")
_MAX_CITATION_CHARS = 38  # '[' + 36 UUID characters + ']'
_BRACKETS = str.maketrans({"【": "[", "】": "]", "［": "[", "］": "]", "﹝": "[", "﹞": "]"})


def normalize_citations(text: str) -> str:
    """Map fullwidth/typographic citation brackets to ASCII so they parse."""
    return text.translate(_BRACKETS)


class CitationFilter:
    """Stream text while dropping invented UUID citation labels.

    A label can arrive across several LLM deltas, so an incomplete leading
    bracket is buffered until it can be classified. Valid citations pass
    through; malformed or unknown UUID labels are dropped before display.
    """

    def __init__(self, allowed: frozenset[UUID]) -> None:
        self._allowed = allowed
        self._buffer = ""

    def push(self, delta: str) -> list[str]:
        """Accept one provider delta and return the safe text it releases."""
        if not delta:
            return []
        self._buffer += normalize_citations(delta)
        emitted: list[str] = []
        while self._buffer:
            chunk, progressed = self._consume()
            emitted.extend(chunk)
            if not progressed:
                break
        return [item for item in emitted if item]

    def flush(self) -> list[str]:
        """Release any buffered trailing text at the end of the stream."""
        remaining, self._buffer = self._buffer, ""
        return [remaining] if remaining else []

    def _consume(self) -> tuple[list[str], bool]:
        bracket = self._buffer.find("[")
        if bracket < 0:
            text, self._buffer = self._buffer, ""
            return [text], True
        if bracket > 0:
            text = self._buffer[:bracket]
            self._buffer = self._buffer[bracket:]
            return [text], True
        end = self._buffer.find("]")
        if end >= 0:
            token = self._buffer[: end + 1]
            self._buffer = self._buffer[end + 1 :]
            return self._emit(token), True
        candidate = self._buffer[1:]
        if len(self._buffer) > _MAX_CITATION_CHARS or not all(
            char in _UUID_CHARS for char in candidate[:36]
        ):
            text, self._buffer = self._buffer[0], self._buffer[1:]
            return [text], True
        return [], False

    def _emit(self, token: str) -> list[str]:
        match = _CITATION.fullmatch(token)
        if match is None:
            return [token]
        try:
            chunk_id = UUID(match.group(1))
        except ValueError:
            return [token]
        return [token] if chunk_id in self._allowed else []
