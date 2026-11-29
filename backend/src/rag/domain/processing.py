"""Framework-free value objects for extraction, OCR and normalization."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from rag.domain.enums import PageClass


@dataclass(frozen=True, slots=True)
class ExtractionConfig:
    """Thresholds supplied by configuration, never hard-coded in extractors."""

    min_chars_per_page: int
    max_replacement_char_ratio: float
    min_alnum_ratio: float
    image_coverage_ocr_ratio: float
    max_pages: int
    ocr_enabled: bool


@dataclass(frozen=True, slots=True)
class NativePage:
    """One page extracted from the original PDF."""

    page_no: int
    text: str
    page_class: PageClass
    char_count: int
    replacement_ratio: float
    image_coverage: float
    method: str
    warnings: tuple[str, ...] = ()

    @property
    def needs_ocr(self) -> bool:
        return self.page_class in (PageClass.OCR_REQUIRED, PageClass.UNCERTAIN)


@dataclass(frozen=True, slots=True)
class OcrPage:
    """OCR text mapped back to an original page number."""

    page_no: int
    text: str
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class OcrResult:
    """Output of one OCR run and the provenance needed for auditability."""

    version_id: UUID
    pages: tuple[OcrPage, ...]
    engine: str
    version: str
    languages: str
    artifact_path: str
    created_at: datetime
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class SourcePage:
    """Input page passed to normalization, with provenance from extraction/OCR."""

    page_no: int
    text: str
    method: str
    ocr_engine: str | None = None
    ocr_version: str | None = None
    warnings: tuple[str, ...] = ()
    text_path: str = ""


@dataclass(frozen=True, slots=True)
class NormalizedPage:
    """Cleaned page text plus extraction provenance."""

    page_no: int
    text: str
    char_count: int
    method: str
    ocr_engine: str | None
    ocr_version: str | None
    warnings: tuple[str, ...]
    text_path: str


@dataclass(frozen=True, slots=True)
class NormalizedDocument:
    """Normalized pages, canonical fingerprint input and metadata artifact."""

    version_id: UUID
    pages: tuple[NormalizedPage, ...]
    canonical_text: str
    text_sha256: str
    metadata_path: str
