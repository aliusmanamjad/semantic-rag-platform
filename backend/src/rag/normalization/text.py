"""Deterministic Unicode and paragraph normalization helpers."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from collections.abc import Sequence

_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_HYPHEN_BREAK = re.compile(r"(?<=\w)-\n(?=\w)")
_PARAGRAPH_BREAK = re.compile(r"\n{3,}")
_TRAILING_SPACE = re.compile(r"[ \t]+\n")


def normalize_text(text: str) -> str:
    """Normalize Unicode and whitespace while preserving page/paragraph breaks."""
    value = unicodedata.normalize("NFC", text.replace("\r\n", "\n").replace("\r", "\n"))
    value = _CONTROL.sub("", value)
    value = _HYPHEN_BREAK.sub("", value)
    value = _TRAILING_SPACE.sub("\n", value)
    return _PARAGRAPH_BREAK.sub("\n\n", value).strip()


def canonical_text(pages: Sequence[tuple[int, str]]) -> str:
    """Build a stable full-text representation with explicit page markers."""
    blocks = [f"--- PAGE {page_no} ---\n{normalize_text(text)}" for page_no, text in pages]
    return "\n\n".join(blocks)


def sha256_text(text: str) -> str:
    """Return the hex SHA-256 of UTF-8 canonical text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()
