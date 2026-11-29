"""Convert between configured local roots and portable stored paths."""

from __future__ import annotations

import uuid
from pathlib import Path

from app.core.config import Settings
from rag.domain.errors import ProcessingError


def original_path(settings: Settings, stored: str) -> Path:
    """Resolve a B2 content-addressed original path against configuration."""
    candidate = Path(stored)
    if candidate.is_absolute():
        return candidate
    return settings.documents_dir / candidate


def stored_artifact(path: Path, settings: Settings) -> str:
    """Store extracted/OCR artifacts relative to the local data root."""
    for root in (settings.extracted_dir.parent, settings.ocr_dir.parent):
        try:
            return path.relative_to(root).as_posix()
        except ValueError:
            continue
    raise ProcessingError("Artifact is outside the configured data directories.")


def canonical_path(settings: Settings, version_id: uuid.UUID) -> Path:
    """Return the canonical text artifact written by normalization."""
    return settings.extracted_dir / str(version_id) / "normalized" / "canonical.txt"


def resolved_artifact(stored: str, settings: Settings) -> Path:
    """Resolve a stored artifact path back to a local file."""
    candidate = Path(stored)
    if candidate.is_absolute():
        return candidate
    head = candidate.parts[0] if candidate.parts else ""
    if head == "extracted":
        return settings.extracted_dir.parent / candidate
    if head == "ocr":
        return settings.ocr_dir.parent / candidate
    raise ProcessingError("Unknown artifact path type.")
