"""Filename and PDF-signature helpers. No filesystem or framework dependencies."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from pathlib import Path

from rag.domain.errors import ValidationError

PDF_SIGNATURE = b"%PDF-"
_UNSAFE = re.compile(r"[^\w.\-]+", re.UNICODE)
_MAX_NAME_LENGTH = 200


def sanitize_filename(name: str) -> str:
    """Return a single, safe path component that keeps a useful basename."""
    base = Path(unicodedata.normalize("NFC", name).replace("\\", "/")).name
    cleaned = _UNSAFE.sub("_", base).strip("._ ") or "document"
    suffix = Path(cleaned).suffix.lower()
    stem = (cleaned[: -len(suffix)] if suffix else cleaned)[
        : _MAX_NAME_LENGTH - len(suffix)
    ].rstrip("._ ")
    return f"{stem or 'document'}{suffix}"


def has_pdf_signature(head: bytes) -> bool:
    """Check the magic bytes; filename and MIME type are never trusted."""
    return head.startswith(PDF_SIGNATURE)


def sha256_bytes(data: bytes) -> str:
    """Return the hex SHA-256 of an in-memory payload."""
    return hashlib.sha256(data).hexdigest()


def content_path(digest: str, suffix: str = ".pdf") -> Path:
    """Return a content-addressed relative path from a hex digest."""
    return Path(digest[:2]) / f"{digest}{suffix}"


def safe_suffix(suffix: str) -> str:
    """Return a validated, lowercase file extension (never a path fragment)."""
    if (
        not suffix.startswith(".")
        or len(suffix) > 12
        or suffix[1:].lower() != suffix[1:]
        or not suffix[1:].isalnum()
    ):
        raise ValidationError("The file extension is invalid.")
    return suffix
