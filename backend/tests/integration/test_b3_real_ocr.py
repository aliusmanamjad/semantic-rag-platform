"""Real OCR integration test; requires Tesseract and Ghostscript on PATH.

These binaries are runtime dependencies of the default ``OcrEngine`` (D-039).
Missing binaries are a real failure, not a reason to skip the test.
"""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest

from rag.extraction import PyMuPdfExtractor
from rag.ocr import OcrmypdfEngine
from tests.fixtures.generate import generate_all

pytestmark = pytest.mark.integration


def test_real_ocr_recognizes_scanned_page(tmp_path: Path) -> None:
    fixtures = tmp_path / "fixtures"
    generate_all(fixtures)
    output = tmp_path / "ocr"

    result = OcrmypdfEngine(PyMuPdfExtractor()).ocr_pages(
        pdf_path=fixtures / "scanned.pdf",
        pages=(1,),
        languages="eng",
        output_dir=output,
        version_id=uuid.uuid4(),
    )

    assert len(result.pages) == 1
    assert result.pages[0].page_no == 1
    assert "SCANNED MEMO 98765" in result.pages[0].text
    assert result.engine == "ocrmypdf+tesseract"
    assert result.languages == "eng"
    assert Path(result.artifact_path).is_file()


def test_real_ocr_only_processes_requested_pages(tmp_path: Path) -> None:
    fixtures = tmp_path / "fixtures"
    generate_all(fixtures)

    result = OcrmypdfEngine(PyMuPdfExtractor()).ocr_pages(
        pdf_path=fixtures / "mixed.pdf",
        pages=(2,),
        languages="eng",
        output_dir=tmp_path / "ocr",
        version_id=uuid.uuid4(),
    )

    assert [page.page_no for page in result.pages] == [2]
    assert "Rasterized appendix" in result.pages[0].text
    assert "Native page text" not in result.pages[0].text
