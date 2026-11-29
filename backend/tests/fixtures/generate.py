"""Generate deterministic PDF fixtures for extraction and OCR tests."""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import pymupdf

logger = logging.getLogger(__name__)
_DIGITAL_TEXT = "Digital invoice\nTotal amount due is 1234.56 USD.\nPayment terms are thirty days."
_SCANNED_TEXT = "SCANNED MEMO 98765"
_MIXED_TEXT = "Native page text with a searchable layer."
DEDUPE_TEXT = """Policy notice 2026
Section one: the platform stores uploaded documents immutably under a content addressed path.
Section two: extraction runs per page and records the method used for every page.
Section three: normalization preserves page markers, paragraph breaks and provenance metadata.
Section four: duplicate detection compares canonical text with previous versions.
Previous versions are compared only inside the same knowledge base.
Section five: an approved document is cleared for chunking and indexing by the administrator."""
DEDUPE_NEAR_TEXT = DEDUPE_TEXT.replace("Policy notice 2026", "Policy notice 2025")
DEDUPE_TOPIC_TEXT = """Reference guide 2026
Chapter A: staff submit a request through the service portal before any access is granted.
Chapter B: the service desk records each request and assigns an owner for follow up.
Chapter C: quarterly reports summarise response times and highlight recurring questions.
Chapter D: archived requests remain searchable for audit and training purposes."""


def generate_all(output: Path) -> None:
    """Write the full deterministic fixture set into `output`."""
    output.mkdir(parents=True, exist_ok=True)
    _write_digital(output / "digital.pdf")
    _write_raster(output / "scanned.pdf", _SCANNED_TEXT)
    _write_mixed(output / "mixed.pdf")
    _write_blank(output / "empty.pdf")
    _write_encrypted(output / "encrypted.pdf")
    (output / "corrupt.pdf").write_bytes(b"%PDF-1.7\nthis is not a valid PDF\n")
    _write_text(output / "dup-base.pdf", DEDUPE_TEXT)
    _write_text(output / "dup-renamed.pdf", DEDUPE_TEXT, title="Renamed copy")
    _write_text(output / "dup-near.pdf", DEDUPE_NEAR_TEXT)
    _write_text(output / "dup-topic.pdf", DEDUPE_TOPIC_TEXT)
    logger.info("Generated 10 PDF fixtures in %s", output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_dir", type=Path)
    args = parser.parse_args()
    generate_all(args.output_dir)


def _write_digital(path: Path) -> None:
    with pymupdf.open() as document:
        page = document.new_page(width=612, height=792)
        page.insert_text((72, 100), _DIGITAL_TEXT, fontsize=14)
        document.save(path, garbage=4, deflate=True)


def _write_text(path: Path, text: str, *, title: str | None = None) -> None:
    with pymupdf.open() as document:
        page = document.new_page(width=612, height=792)
        page.insert_text((72, 100), text, fontsize=9)
        if title is not None:
            document.set_metadata({"title": title})
        document.save(path, garbage=4, deflate=True)


def _write_raster(path: Path, text: str) -> None:
    with pymupdf.open() as source:
        page = source.new_page(width=612, height=792)
        page.insert_text((72, 120), text, fontsize=22)
        pixmap = page.get_pixmap(dpi=150)
    with pymupdf.open() as document:
        target = document.new_page(width=612, height=792)
        target.insert_image(target.rect, pixmap=pixmap)
        document.save(path, garbage=4, deflate=True)


def _write_mixed(path: Path) -> None:
    raster_pixmap = _text_pixmap("Rasterized appendix with scanned figures.")
    with pymupdf.open() as document:
        native = document.new_page(width=612, height=792)
        native.insert_text((72, 100), _MIXED_TEXT, fontsize=14)
        raster = document.new_page(width=612, height=792)
        raster.insert_image(raster.rect, pixmap=raster_pixmap)
        document.save(path, garbage=4, deflate=True)


def _write_blank(path: Path) -> None:
    with pymupdf.open() as document:
        document.new_page(width=612, height=792)
        document.save(path, garbage=4, deflate=True)


def _write_encrypted(path: Path) -> None:
    with pymupdf.open() as document:
        page = document.new_page(width=612, height=792)
        page.insert_text((72, 100), _DIGITAL_TEXT, fontsize=14)
        document.save(
            path,
            encryption=pymupdf.PDF_ENCRYPT_AES_256,
            owner_pw="owner-secret",
            user_pw="user-secret",
        )


def _text_pixmap(text: str) -> pymupdf.Pixmap:
    with pymupdf.open() as source:
        page = source.new_page(width=612, height=792)
        page.insert_text((72, 120), text, fontsize=22)
        return page.get_pixmap(dpi=150)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
