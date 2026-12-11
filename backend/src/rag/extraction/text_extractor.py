"""Text/HTML implementation of the extraction port for non-PDF sources."""

from __future__ import annotations

from pathlib import Path

from rag.domain.enums import PageClass
from rag.domain.errors import ProcessingError
from rag.domain.processing import ExtractionConfig, NativePage
from rag.ports.pdf_extractor import PdfExtractor

_TEXT_SUFFIXES = frozenset({".txt", ".md", ".text"})
_FORM_FEED = "\f"


class TextExtractor:
    """Turn a plain-text capture into pages without OCR or PDF tooling.

    The crawler already normalizes HTML into readable text, so a text source is
    one page unless it contains form feeds, which mark explicit page breaks.
    """

    def page_count(self, path: Path) -> int:
        return len(self._pages(self._read(path)))

    def extract(self, path: Path, config: ExtractionConfig) -> tuple[NativePage, ...]:
        pages: list[NativePage] = []
        for index, text in enumerate(self._pages(self._read(path))):
            cleaned = text.strip()
            pages.append(
                NativePage(
                    page_no=index + 1,
                    text=cleaned,
                    page_class=PageClass.NATIVE,
                    char_count=len(cleaned),
                    replacement_ratio=self._replacement_ratio(cleaned),
                    image_coverage=0.0,
                    method="text",
                )
            )
        return tuple(pages)

    def read_page_text(self, path: Path) -> dict[int, str]:
        return {index + 1: text for index, text in enumerate(self._pages(self._read(path)))}

    @staticmethod
    def _pages(text: str) -> list[str]:
        if _FORM_FEED in text:
            return [page for page in text.split(_FORM_FEED) if page.strip()]
        return [text] if text.strip() else []

    @staticmethod
    def _read(path: Path) -> str:
        if not path.is_file():
            raise ProcessingError("The text source does not exist.")
        if path.suffix.lower() not in _TEXT_SUFFIXES:
            raise ProcessingError("The source is not a supported text document.")
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            raise ProcessingError("The text source could not be read.") from exc
        if not text.strip():
            raise ProcessingError("The text source is empty.")
        return text

    @staticmethod
    def _replacement_ratio(text: str) -> float:
        if not text:
            return 0.0
        return text.count("\ufffd") / len(text)


__all__ = ["TextExtractor", "PdfExtractor"]
