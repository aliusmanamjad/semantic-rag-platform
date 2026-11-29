"""OCRmyPDF implementation of the OCR port. Requires the Tesseract binary."""

from __future__ import annotations

import logging
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

import ocrmypdf
import pymupdf

from rag.domain.errors import ProcessingError
from rag.domain.processing import OcrPage, OcrResult
from rag.ports.pdf_extractor import PdfExtractor


class _WarningCollector(logging.Handler):
    def __init__(self) -> None:
        super().__init__(level=logging.WARNING)
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


class OcrmypdfEngine:
    """Build a target-page subset, OCR it and return mapped page text."""

    def __init__(self, extractor: PdfExtractor, *, jobs: int = 1, timeout_sec: float = 300) -> None:
        self._extractor = extractor
        self._jobs = jobs
        self._timeout_sec = timeout_sec

    @property
    def name(self) -> str:
        return "ocrmypdf+tesseract"

    def version(self) -> str:
        return ocrmypdf.__version__

    def ocr_pages(
        self,
        *,
        pdf_path: Path,
        pages: tuple[int, ...],
        languages: str,
        output_dir: Path,
        version_id: UUID,
    ) -> OcrResult:
        if not pages:
            raise ProcessingError("No pages were selected for OCR.")
        output_dir.mkdir(parents=True, exist_ok=True)
        subset = output_dir / f"subset-{version_id}.pdf"
        artifact = output_dir / f"ocr-{version_id}.pdf"
        self._build_subset(pdf_path, pages, subset)
        warnings = self._run_ocr(subset, artifact, languages)
        text_by_index = self._extractor.read_page_text(artifact)
        ocr_pages = tuple(self._map_pages(pages, text_by_index))
        return OcrResult(
            version_id=version_id,
            pages=ocr_pages,
            engine=self.name,
            version=self.version(),
            languages=languages,
            artifact_path=str(artifact),
            created_at=datetime.now(UTC),
            warnings=tuple(warnings),
        )

    @staticmethod
    def _build_subset(pdf_path: Path, pages: tuple[int, ...], subset: Path) -> None:
        try:
            with pymupdf.open(pdf_path) as source, pymupdf.open() as target:  # type: ignore[no-untyped-call]  # PyMuPDF has incomplete annotations
                for page_no in pages:
                    index = page_no - 1
                    if index < 0 or index >= source.page_count:
                        raise ProcessingError(f"Page {page_no} is outside the PDF.")
                    target.insert_pdf(source, from_page=index, to_page=index)
                target.save(subset, garbage=4, deflate=True)
        except ProcessingError:
            raise
        except Exception as exc:
            raise ProcessingError("The OCR page subset could not be built.") from exc

    def _run_ocr(self, subset: Path, artifact: Path, languages: str) -> list[str]:
        collector = _WarningCollector()
        logger = logging.getLogger("ocrmypdf")
        logger.addHandler(collector)
        try:
            ocrmypdf.ocr(
                subset,
                artifact,
                language=tuple(languages.replace("+", " ").split()),
                force_ocr=True,
                skip_text=False,
                output_type="pdf",
                optimize=0,
                jobs=self._jobs,
                use_threads=True,
                progress_bar=False,
                tesseract_timeout=self._timeout_sec,
            )
        except Exception as exc:
            raise ProcessingError("OCR failed; verify the OCR runtime dependencies.") from exc
        finally:
            logger.removeHandler(collector)
        return collector.messages

    @staticmethod
    def _map_pages(pages: tuple[int, ...], text_by_index: dict[int, str]) -> list[OcrPage]:
        mapped: list[OcrPage] = []
        for index, page_no in enumerate(pages, start=1):
            text = text_by_index.get(index, "")
            warnings = () if text.strip() else ("OCR_RETURNED_EMPTY_TEXT",)
            mapped.append(OcrPage(page_no=page_no, text=text, warnings=warnings))
        return mapped


__all__ = ["OcrmypdfEngine"]
