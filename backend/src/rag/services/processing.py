"""Public framework-free facade for extraction, OCR and normalization."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from uuid import UUID

from rag.domain.processing import (
    ExtractionConfig,
    NativePage,
    NormalizedDocument,
    OcrResult,
    SourcePage,
)
from rag.normalization import normalize_document
from rag.ports import OcrEngine, PdfExtractor


@dataclass(frozen=True, slots=True)
class ExtractionArtifact:
    """Native pages and the text files written for later steps."""

    pages: tuple[NativePage, ...]
    text_paths: dict[int, str]


def extract_version(
    *,
    version_id: UUID,
    pdf_path: Path,
    output_dir: Path,
    extractor: PdfExtractor,
    config: ExtractionConfig,
) -> ExtractionArtifact:
    """Extract pages and persist their native text under the version."""
    pages = extractor.extract(pdf_path, config)
    output_dir.mkdir(parents=True, exist_ok=True)
    paths: dict[int, str] = {}
    for page in pages:
        path = output_dir / f"page-{page.page_no}.txt"
        path.write_text(page.text, encoding="utf-8")
        paths[page.page_no] = str(path)
    return ExtractionArtifact(pages=pages, text_paths=paths)


def selected_ocr_pages(pages: tuple[NativePage, ...], *, ocr_enabled: bool) -> tuple[int, ...]:
    """Return only pages flagged for OCR; empty when OCR is disabled."""
    if not ocr_enabled:
        return ()
    return tuple(page.page_no for page in pages if page.needs_ocr)


def ocr_version(
    *,
    pdf_path: Path,
    pages: tuple[int, ...],
    engine: OcrEngine,
    languages: str,
    output_dir: Path,
    version_id: UUID,
) -> OcrResult:
    """Run the configured OCR engine on the selected pages."""
    return engine.ocr_pages(
        pdf_path=pdf_path,
        pages=pages,
        languages=languages,
        output_dir=output_dir,
        version_id=version_id,
    )


def merge_ocr(
    *,
    sources: tuple[SourcePage, ...],
    result: OcrResult,
    output_dir: Path,
) -> tuple[SourcePage, ...]:
    """Map OCR output back to original page numbers and persist page text."""
    by_page = {page.page_no: page for page in result.pages}
    output_dir.mkdir(parents=True, exist_ok=True)
    merged: list[SourcePage] = []
    for source in sources:
        recognized = by_page.get(source.page_no)
        if recognized is None:
            merged.append(source)
            continue
        path = output_dir / f"page-{source.page_no}.txt"
        path.write_text(recognized.text, encoding="utf-8")
        merged.append(
            SourcePage(
                page_no=source.page_no,
                text=recognized.text,
                method=result.engine,
                ocr_engine=result.engine,
                ocr_version=result.version,
                warnings=(*source.warnings, *recognized.warnings),
                text_path=str(path),
            )
        )
    return tuple(merged)


def normalized_sources(
    pages: tuple[NativePage, ...], text_paths: dict[int, str]
) -> tuple[SourcePage, ...]:
    """Convert native pages to normalization input when no OCR was needed."""
    return tuple(_native_source(page, text_paths.get(page.page_no, "")) for page in pages)


def normalize_version(
    *,
    version_id: UUID,
    pages: tuple[SourcePage, ...],
    title: str,
    filename: str,
    output_dir: Path,
) -> NormalizedDocument:
    """Normalize text and write page/canonical/metadata artifacts."""
    return normalize_document(
        version_id=version_id,
        pages=pages,
        title=title,
        filename=filename,
        output_dir=output_dir,
    )


def _native_source(page: NativePage, text_path: str) -> SourcePage:
    return SourcePage(
        page_no=page.page_no,
        text=page.text,
        method=page.method,
        warnings=page.warnings,
        text_path=text_path,
    )
