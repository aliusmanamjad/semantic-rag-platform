"""B3 unit tests for extraction, OCR mapping and normalization."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from pathlib import Path

import pytest

from rag.domain.enums import PageClass
from rag.domain.errors import ProcessingError
from rag.domain.processing import (
    ExtractionConfig,
    NativePage,
    OcrPage,
    OcrResult,
    SourcePage,
)
from rag.extraction import PyMuPdfExtractor
from rag.ocr import OcrmypdfEngine
from rag.services import (
    extract_version,
    merge_ocr,
    normalize_version,
    selected_ocr_pages,
)
from tests.fixtures.generate import generate_all

pytestmark = pytest.mark.unit

CONFIG = ExtractionConfig(
    min_chars_per_page=25,
    max_replacement_char_ratio=0.02,
    min_alnum_ratio=0.2,
    image_coverage_ocr_ratio=0.6,
    max_pages=100,
    ocr_enabled=True,
)


class FakeOcrEngine:
    """Deterministic OCR stand-in used by orchestration tests."""

    name = "fake-ocr"

    def __init__(self) -> None:
        self.calls: list[tuple[int, ...]] = []

    def version(self) -> str:
        return "1.0"

    def ocr_pages(
        self,
        *,
        pdf_path: Path,
        pages: tuple[int, ...],
        languages: str,
        output_dir: Path,
        version_id: uuid.UUID,
    ) -> OcrResult:
        self.calls.append(pages)
        output_dir.mkdir(parents=True, exist_ok=True)
        artifact = output_dir / f"ocr-{version_id}.pdf"
        artifact.write_bytes(b"%PDF-fake")
        return OcrResult(
            version_id=version_id,
            pages=tuple(
                OcrPage(page_no=page_no, text=f"OCR TEXT PAGE {page_no}") for page_no in pages
            ),
            engine=self.name,
            version=self.version(),
            languages=languages,
            artifact_path=str(artifact),
            created_at=datetime.now(UTC),
        )


@pytest.fixture
def fixtures(tmp_path: Path) -> Path:
    directory = tmp_path / "fixtures"
    generate_all(directory)
    return directory


def test_pages_are_classified_by_configurable_thresholds(fixtures: Path) -> None:
    extractor = PyMuPdfExtractor()
    digital = extractor.extract(fixtures / "digital.pdf", CONFIG)
    scanned = extractor.extract(fixtures / "scanned.pdf", CONFIG)
    mixed = extractor.extract(fixtures / "mixed.pdf", CONFIG)
    empty = extractor.extract(fixtures / "empty.pdf", CONFIG)

    assert [page.page_class for page in digital] == [PageClass.NATIVE]
    assert [page.page_class for page in scanned] == [PageClass.OCR_REQUIRED]
    assert [page.page_class for page in mixed] == [PageClass.NATIVE, PageClass.OCR_REQUIRED]
    assert [page.page_class for page in empty] == [PageClass.OCR_REQUIRED]
    assert selected_ocr_pages(tuple(mixed), ocr_enabled=True) == (2,)


def test_ocr_disabled_marks_pages_uncertain(fixtures: Path) -> None:
    disabled = ExtractionConfig(
        min_chars_per_page=CONFIG.min_chars_per_page,
        max_replacement_char_ratio=CONFIG.max_replacement_char_ratio,
        min_alnum_ratio=CONFIG.min_alnum_ratio,
        image_coverage_ocr_ratio=CONFIG.image_coverage_ocr_ratio,
        max_pages=CONFIG.max_pages,
        ocr_enabled=False,
    )
    pages = PyMuPdfExtractor().extract(fixtures / "scanned.pdf", disabled)
    assert pages[0].page_class is PageClass.UNCERTAIN
    assert "OCR_DISABLED" in pages[0].warnings
    assert selected_ocr_pages(pages, ocr_enabled=False) == ()


def test_char_distribution_threshold_triggers_ocr() -> None:
    garbage = "@@@###$$$%%%^^^&&&***((()))___+++"
    page_class, _warnings = PyMuPdfExtractor._classify(garbage, 0.0, CONFIG)
    assert page_class is PageClass.OCR_REQUIRED
    assert PyMuPdfExtractor._alnum_ratio("Digital invoice 123") > 0.5


def test_corrupt_encrypted_and_missing_pdfs_are_rejected(fixtures: Path) -> None:
    extractor = PyMuPdfExtractor()
    for name in ("corrupt.pdf", "encrypted.pdf", "missing.pdf"):
        with pytest.raises(ProcessingError):
            extractor.extract(fixtures / name, CONFIG)


def test_extract_version_persists_native_page_text(tmp_path: Path, fixtures: Path) -> None:
    version_id = uuid.uuid4()
    output = tmp_path / "extracted"
    artifact = extract_version(
        version_id=version_id,
        pdf_path=fixtures / "mixed.pdf",
        output_dir=output,
        extractor=PyMuPdfExtractor(),
        config=CONFIG,
    )
    assert len(artifact.pages) == 2
    assert Path(artifact.text_paths[1]).read_text(encoding="utf-8")
    assert Path(artifact.text_paths[2]).read_text(encoding="utf-8") == ""


def test_merge_ocr_maps_results_to_original_page_numbers(tmp_path: Path) -> None:
    native = (
        NativePage(1, "first", PageClass.NATIVE, 5, 0.0, 0.0, "pymupdf"),
        NativePage(2, "", PageClass.OCR_REQUIRED, 0, 0.0, 1.0, "pymupdf"),
    )
    sources = tuple(
        SourcePage(page_no=page.page_no, text=page.text, method=page.method) for page in native
    )
    result = FakeOcrEngine().ocr_pages(
        pdf_path=Path("unused.pdf"),
        pages=(2,),
        languages="eng",
        output_dir=tmp_path,
        version_id=uuid.uuid4(),
    )
    merged = merge_ocr(sources=sources, result=result, output_dir=tmp_path / "ocr")
    assert [page.page_no for page in merged] == [1, 2]
    assert merged[0].method == "pymupdf"
    assert merged[1].text == "OCR TEXT PAGE 2"
    assert merged[1].ocr_engine == "fake-ocr"
    assert Path(merged[1].text_path).read_text(encoding="utf-8") == "OCR TEXT PAGE 2"


def test_normalization_is_deterministic_and_page_aware(tmp_path: Path) -> None:
    version_id = uuid.uuid4()
    pages = (
        SourcePage(1, "Café\r\nline-\nbreak   \n\n\n\nnext", "pymupdf"),
        SourcePage(2, "second page", "fake-ocr", "fake-ocr", "1.0"),
    )
    first = normalize_version(
        version_id=version_id,
        pages=pages,
        title="Title",
        filename="guide.pdf",
        output_dir=tmp_path / "first",
    )
    second = normalize_version(
        version_id=version_id,
        pages=pages,
        title="Title",
        filename="guide.pdf",
        output_dir=tmp_path / "second",
    )
    assert first.text_sha256 == second.text_sha256
    assert "--- PAGE 1 ---" in first.canonical_text
    assert "--- PAGE 2 ---" in first.canonical_text
    assert "Café\nlinebreak\n\nnext" in first.canonical_text
    assert first.pages[1].ocr_engine == "fake-ocr"
    assert Path(first.pages[0].text_path).read_text(encoding="utf-8").startswith("Café")


def test_subset_builder_keeps_only_requested_pages(tmp_path: Path, fixtures: Path) -> None:
    extractor = PyMuPdfExtractor()
    engine = OcrmypdfEngine(extractor)
    subset = tmp_path / "subset.pdf"
    engine._build_subset(fixtures / "mixed.pdf", (2,), subset)
    assert extractor.page_count(subset) == 1
    mapped = engine._map_pages((2,), extractor.read_page_text(subset))
    assert mapped[0].page_no == 2
    assert mapped[0].warnings == ("OCR_RETURNED_EMPTY_TEXT",)
