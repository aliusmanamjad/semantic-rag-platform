"""Port for reading original and OCR'd PDFs without framework dependencies."""

from __future__ import annotations

from pathlib import Path
from typing import Protocol

from rag.domain.processing import ExtractionConfig, NativePage


class PdfExtractor(Protocol):
    """Extract native per-page text and classify pages for OCR."""

    def page_count(self, path: Path) -> int:
        """Return the page count after readability and encryption checks."""
        ...

    def extract(self, path: Path, config: ExtractionConfig) -> tuple[NativePage, ...]:
        """Extract ordered pages with the metrics used for classification."""
        ...

    def read_page_text(self, path: Path) -> dict[int, str]:
        """Read plain text from an OCR'd PDF, keyed by 1-based page number."""
        ...
