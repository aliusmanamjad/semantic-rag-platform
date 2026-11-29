"""PyMuPDF implementation of the PDF extraction port."""

from __future__ import annotations

from pathlib import Path

import pymupdf

from rag.domain.enums import PageClass
from rag.domain.errors import ProcessingError
from rag.domain.files import has_pdf_signature
from rag.domain.processing import ExtractionConfig, NativePage
from rag.ports.pdf_extractor import PdfExtractor

_SIGNATURE_BYTES = 5


class PyMuPdfExtractor:
    """Extract text and page metrics from original or OCR'd PDFs."""

    def page_count(self, path: Path) -> int:
        with self._open(path) as document:
            return int(document.page_count)

    def extract(self, path: Path, config: ExtractionConfig) -> tuple[NativePage, ...]:
        pages: list[NativePage] = []
        with self._open(path) as document:
            for index in range(document.page_count):
                page = document.load_page(index)
                text = page.get_text("text", sort=True)
                coverage = self._image_coverage(page)
                page_class, warnings = self._classify(text, coverage, config)
                pages.append(
                    NativePage(
                        page_no=index + 1,
                        text=text,
                        page_class=page_class,
                        char_count=len(text.strip()),
                        replacement_ratio=self._replacement_ratio(text),
                        image_coverage=coverage,
                        method="pymupdf",
                        warnings=warnings,
                    )
                )
        return tuple(pages)

    def read_page_text(self, path: Path) -> dict[int, str]:
        result: dict[int, str] = {}
        with self._open(path) as document:
            for index in range(document.page_count):
                result[index + 1] = document.load_page(index).get_text("text", sort=True)
        return result

    def _open(self, path: Path) -> pymupdf.Document:
        if not path.is_file():
            raise ProcessingError("The PDF does not exist.")
        with path.open("rb") as stream:
            head = stream.read(_SIGNATURE_BYTES)
        if not has_pdf_signature(head):
            raise ProcessingError("The PDF signature is invalid.")
        try:
            document = pymupdf.open(path)  # type: ignore[no-untyped-call]  # PyMuPDF has incomplete annotations
        except Exception as exc:
            raise ProcessingError("The PDF could not be opened.") from exc
        if document.needs_pass:
            document.close()  # type: ignore[no-untyped-call]  # PyMuPDF has incomplete annotations
            raise ProcessingError("Encrypted PDFs are not supported.")
        if document.page_count == 0:
            document.close()  # type: ignore[no-untyped-call]  # PyMuPDF has incomplete annotations
            raise ProcessingError("The PDF contains no pages.")
        return document

    @staticmethod
    def _replacement_ratio(text: str) -> float:
        if not text:
            return 0.0
        return text.count("\ufffd") / len(text)

    @staticmethod
    def _alnum_ratio(text: str) -> float:
        visible = [char for char in text if not char.isspace()]
        if not visible:
            return 0.0
        return sum(char.isalnum() for char in visible) / len(visible)

    @staticmethod
    def _classify(
        text: str, image_coverage: float, config: ExtractionConfig
    ) -> tuple[PageClass, tuple[str, ...]]:
        warnings: list[str] = []
        needs_ocr = (
            len(text.strip()) < config.min_chars_per_page
            or PyMuPdfExtractor._replacement_ratio(text) > config.max_replacement_char_ratio
            or PyMuPdfExtractor._alnum_ratio(text) < config.min_alnum_ratio
            or image_coverage >= config.image_coverage_ocr_ratio
        )
        if not needs_ocr:
            return PageClass.NATIVE, ()
        if not config.ocr_enabled:
            warnings.append("OCR_DISABLED")
            return PageClass.UNCERTAIN, tuple(warnings)
        return PageClass.OCR_REQUIRED, tuple(warnings)

    @staticmethod
    def _image_coverage(page: pymupdf.Page) -> float:
        rect = page.rect
        page_area = abs(rect.width * rect.height)
        if page_area <= 0:
            return 0.0
        covered = 0.0
        for info in page.get_image_info():
            bbox = info.get("bbox")
            if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
                continue
            image_rect = pymupdf.Rect(bbox)  # type: ignore[no-untyped-call]  # PyMuPDF has incomplete annotations
            intersection = image_rect & rect
            if not intersection.is_empty:
                covered += abs(intersection.width * intersection.height)
        return min(1.0, float(covered) / float(page_area))


__all__ = ["PyMuPdfExtractor", "PdfExtractor"]
