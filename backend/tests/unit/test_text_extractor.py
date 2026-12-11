"""Unit coverage for text extraction and format routing."""

from __future__ import annotations

from pathlib import Path

import pytest

from app.services.extractor import CompositeExtractor
from rag.domain.enums import PageClass
from rag.domain.errors import ProcessingError
from rag.domain.processing import ExtractionConfig, NativePage
from rag.extraction import TextExtractor


def _config() -> ExtractionConfig:
    return ExtractionConfig(
        min_chars_per_page=25,
        max_replacement_char_ratio=0.02,
        min_alnum_ratio=0.2,
        image_coverage_ocr_ratio=0.6,
        max_pages=500,
        ocr_enabled=True,
    )


def test_text_extractor_reads_one_page(tmp_path: Path) -> None:
    source = tmp_path / "page.txt"
    source.write_text("Lahore Development Authority publishes public notices.", encoding="utf-8")
    extractor = TextExtractor()
    assert extractor.page_count(source) == 1
    pages = extractor.extract(source, _config())
    assert len(pages) == 1
    assert pages[0].page_class is PageClass.NATIVE
    assert pages[0].method == "text"
    assert pages[0].char_count == len(pages[0].text)
    assert not pages[0].needs_ocr
    assert extractor.read_page_text(source) == {1: pages[0].text}


def test_text_extractor_splits_form_feeds(tmp_path: Path) -> None:
    source = tmp_path / "multi.txt"
    source.write_text("First page content here.\fSecond page content here.", encoding="utf-8")
    pages = TextExtractor().extract(source, _config())
    assert [page.page_no for page in pages] == [1, 2]
    assert pages[1].text == "Second page content here."


def test_text_extractor_rejects_empty_or_wrong_format(tmp_path: Path) -> None:
    empty = tmp_path / "empty.txt"
    empty.write_text("   \n", encoding="utf-8")
    with pytest.raises(ProcessingError):
        TextExtractor().page_count(empty)
    wrong = tmp_path / "page.exe"
    wrong.write_text("not text", encoding="utf-8")
    with pytest.raises(ProcessingError):
        TextExtractor().page_count(wrong)


class RecordingExtractor:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def page_count(self, path: Path) -> int:
        self.calls.append(f"count:{path.suffix}")
        return 1

    def extract(self, path: Path, config: ExtractionConfig) -> tuple[NativePage, ...]:
        self.calls.append(f"extract:{path.suffix}")
        return ()

    def read_page_text(self, path: Path) -> dict[int, str]:
        self.calls.append(f"read:{path.suffix}")
        return {}


def test_composite_routes_by_suffix(tmp_path: Path) -> None:
    pdf = RecordingExtractor()
    text = RecordingExtractor()
    composite = CompositeExtractor(pdf, text)
    composite.page_count(Path("a.pdf"))
    composite.page_count(Path("b.txt"))
    composite.extract(Path("c.txt"), _config())
    assert pdf.calls == ["count:.pdf"]
    assert text.calls == ["count:.txt", "extract:.txt"]


def test_composite_rejects_unknown_format() -> None:
    composite = CompositeExtractor(RecordingExtractor(), RecordingExtractor())
    with pytest.raises(ProcessingError):
        composite.page_count(Path("archive.zip"))
