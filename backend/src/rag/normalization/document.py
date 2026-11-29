"""Persist normalized pages and provenance under a document version."""

from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID

from rag.domain.processing import NormalizedDocument, NormalizedPage, SourcePage
from rag.normalization.text import canonical_text, normalize_text, sha256_text


def normalize_document(
    *,
    version_id: UUID,
    pages: Sequence[SourcePage],
    title: str,
    filename: str,
    output_dir: Path,
) -> NormalizedDocument:
    """Write page text, canonical text and metadata; return their manifest."""
    output_dir.mkdir(parents=True, exist_ok=True)
    normalized: list[NormalizedPage] = []
    for source in pages:
        text = normalize_text(source.text)
        path = output_dir / f"page-{source.page_no}.txt"
        path.write_text(text, encoding="utf-8")
        normalized.append(
            NormalizedPage(
                page_no=source.page_no,
                text=text,
                char_count=len(text),
                method=source.method,
                ocr_engine=source.ocr_engine,
                ocr_version=source.ocr_version,
                warnings=source.warnings,
                text_path=str(path),
            )
        )
    canonical = canonical_text([(page.page_no, page.text) for page in normalized])
    canonical_path = output_dir / "canonical.txt"
    canonical_path.write_text(canonical, encoding="utf-8")
    metadata_path = _write_metadata(
        output_dir=output_dir,
        version_id=version_id,
        title=title,
        filename=filename,
        normalized=normalized,
        canonical_path=canonical_path,
    )
    return NormalizedDocument(
        version_id=version_id,
        pages=tuple(normalized),
        canonical_text=canonical,
        text_sha256=sha256_text(canonical),
        metadata_path=str(metadata_path),
    )


def _write_metadata(
    *,
    output_dir: Path,
    version_id: UUID,
    title: str,
    filename: str,
    normalized: Sequence[NormalizedPage],
    canonical_path: Path,
) -> Path:
    payload: dict[str, object] = {
        "version_id": str(version_id),
        "title": title,
        "filename": filename,
        "normalized_at": datetime.now(UTC).isoformat(),
        "canonical_path": str(canonical_path),
        "pages": [
            {
                "page_no": page.page_no,
                "method": page.method,
                "ocr_engine": page.ocr_engine,
                "ocr_version": page.ocr_version,
                "warnings": list(page.warnings),
                "char_count": page.char_count,
                "text_path": page.text_path,
            }
            for page in normalized
        ],
    }
    path = output_dir / "metadata.json"
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return path
