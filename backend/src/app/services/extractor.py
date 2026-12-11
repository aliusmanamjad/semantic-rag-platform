"""Select the extractor that matches a stored version's file format."""

from __future__ import annotations

from pathlib import Path

from rag.domain.errors import ProcessingError
from rag.domain.processing import ExtractionConfig, NativePage
from rag.ports.pdf_extractor import PdfExtractor

_TEXT_SUFFIXES = frozenset({".txt", ".md", ".text"})


class CompositeExtractor:
    """Route PDF originals and normalized text captures to their extractor.

    Both implementations satisfy the same port, so the processing pipeline does
    not need to know whether a version came from an upload or the web crawler.
    """

    def __init__(self, pdf: PdfExtractor, text: PdfExtractor) -> None:
        self._pdf = pdf
        self._text = text

    def page_count(self, path: Path) -> int:
        return self._select(path).page_count(path)

    def extract(self, path: Path, config: ExtractionConfig) -> tuple[NativePage, ...]:
        return self._select(path).extract(path, config)

    def read_page_text(self, path: Path) -> dict[int, str]:
        return self._select(path).read_page_text(path)

    def _select(self, path: Path) -> PdfExtractor:
        suffix = path.suffix.lower()
        if suffix in _TEXT_SUFFIXES:
            return self._text
        if suffix == ".pdf":
            return self._pdf
        raise ProcessingError("The source format is not supported.")


__all__ = ["CompositeExtractor"]
