"""Read and write page extraction records without leaking ORM objects."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.db.enums import PageClass
from app.db.models.catalog import PageExtraction
from app.services.artifact_paths import resolved_artifact, stored_artifact
from rag.domain.errors import ProcessingError
from rag.domain.processing import NormalizedPage, OcrResult, SourcePage
from rag.services.processing import ExtractionArtifact


@dataclass(frozen=True, slots=True)
class PageRecord:
    page_no: int
    text: str
    method: str
    page_class: PageClass
    ocr_engine: str | None
    ocr_version: str | None
    warnings: tuple[str, ...]
    text_path: str


def load_pages(
    factory: sessionmaker[Session], settings: Settings, version_id: uuid.UUID
) -> tuple[PageRecord, ...]:
    """Load page metadata and its stored text for normalization."""
    with factory() as session:
        rows = session.scalars(
            select(PageExtraction)
            .where(PageExtraction.version_id == version_id)
            .order_by(PageExtraction.page_no)
        ).all()
        records: list[PageRecord] = []
        for row in rows:
            path = resolved_artifact(row.text_path, settings)
            if not path.is_file():
                raise ProcessingError(f"Page text for page {row.page_no} is missing.")
            records.append(
                PageRecord(
                    page_no=row.page_no,
                    text=path.read_text(encoding="utf-8"),
                    method=row.method,
                    page_class=row.page_class,
                    ocr_engine=row.ocr_engine,
                    ocr_version=row.ocr_version,
                    warnings=tuple(row.warnings or ()),
                    text_path=row.text_path,
                )
            )
        return tuple(records)


def persist_native(
    factory: sessionmaker[Session],
    settings: Settings,
    version_id: uuid.UUID,
    artifact: ExtractionArtifact,
) -> None:
    """Replace page records with native extraction results."""
    with factory() as session:
        session.execute(delete(PageExtraction).where(PageExtraction.version_id == version_id))
        for page in artifact.pages:
            session.add(
                PageExtraction(
                    version_id=version_id,
                    page_no=page.page_no,
                    page_class=PageClass(page.page_class.value),
                    method=page.method,
                    char_count=page.char_count,
                    warnings=list(page.warnings),
                    text_path=stored_artifact(_path(artifact.text_paths, page.page_no), settings),
                )
            )
        session.commit()


def persist_ocr(
    factory: sessionmaker[Session],
    settings: Settings,
    version_id: uuid.UUID,
    result: OcrResult,
    pages: tuple[SourcePage, ...],
) -> None:
    """Attach OCR provenance and text paths to the affected pages."""
    with factory() as session:
        for page in pages:
            if page.ocr_engine is None:
                continue
            path = stored_artifact(_path({page.page_no: page.text_path}, page.page_no), settings)
            updated = session.execute(
                update(PageExtraction)
                .where(
                    PageExtraction.version_id == version_id,
                    PageExtraction.page_no == page.page_no,
                )
                .values(
                    method=result.engine,
                    ocr_engine=result.engine,
                    ocr_version=result.version,
                    ocr_languages=result.languages,
                    ocr_at=result.created_at,
                    warnings=list(page.warnings),
                    text_path=path,
                )
            )
            if updated.rowcount != 1:
                raise ProcessingError(f"OCR page {page.page_no} has no extraction record.")
        session.commit()


def persist_normalized(
    factory: sessionmaker[Session],
    settings: Settings,
    version_id: uuid.UUID,
    pages: tuple[NormalizedPage, ...],
) -> None:
    """Point page records at normalized text while retaining OCR provenance."""
    with factory() as session:
        for page in pages:
            path = stored_artifact(_path({page.page_no: page.text_path}, page.page_no), settings)
            session.execute(
                update(PageExtraction)
                .where(
                    PageExtraction.version_id == version_id,
                    PageExtraction.page_no == page.page_no,
                )
                .values(char_count=page.char_count, warnings=list(page.warnings), text_path=path)
            )
        session.commit()


def _path(paths: dict[int, str], page_no: int) -> Path:
    value = paths.get(page_no)
    if not value:
        raise ProcessingError(f"Missing text path for page {page_no}.")
    return Path(value)
