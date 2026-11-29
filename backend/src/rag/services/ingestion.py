"""Framework-free upload validation used by the ingestion engine."""

from __future__ import annotations

from dataclasses import dataclass

from rag.domain.enums import DocumentStatus
from rag.domain.errors import ValidationError
from rag.domain.files import has_pdf_signature, sanitize_filename
from rag.domain.lifecycle import initial_state


@dataclass(frozen=True)
class ValidatedUpload:
    """Metadata derived from file bytes, never from client headers."""

    safe_filename: str
    sha256: str
    size: int
    status: DocumentStatus


def validate_upload(
    *,
    filename: str,
    head: bytes,
    size: int,
    max_bytes: int,
    sha256: str,
) -> ValidatedUpload:
    """Validate the wire format; `sha256` must cover the complete stream."""
    if size <= 0:
        raise ValidationError("The uploaded file is empty.")
    if size > max_bytes:
        raise ValidationError("The uploaded file exceeds the size limit.")
    if not has_pdf_signature(head):
        raise ValidationError("The uploaded file is not a PDF.")
    safe_name = sanitize_filename(filename)
    if not safe_name.lower().endswith(".pdf"):
        raise ValidationError("Only PDF files are accepted.")
    if len(sha256) != 64:
        raise ValidationError("Invalid content digest.")
    return ValidatedUpload(
        safe_filename=safe_name,
        sha256=sha256.lower(),
        size=size,
        status=initial_state(),
    )
