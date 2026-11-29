"""Port for OCR engines used by the ingestion pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol
from uuid import UUID

from rag.domain.processing import OcrResult


class OcrEngine(Protocol):
    """Recognize selected pages of a PDF and persist its original output."""

    @property
    def name(self) -> str:
        """Stable engine identifier recorded on every OCR'd page."""
        ...

    def version(self) -> str:
        """Engine version recorded on every OCR'd page."""
        ...

    def ocr_pages(
        self,
        *,
        pdf_path: Path,
        pages: tuple[int, ...],
        languages: str,
        output_dir: Path,
        version_id: UUID,
    ) -> OcrResult:
        """OCR only the requested pages and return text plus provenance."""
        ...
