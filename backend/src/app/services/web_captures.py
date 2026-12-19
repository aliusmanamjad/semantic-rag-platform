"""Join the local capture sources with library document state.

The website manifest only knows what was downloaded, and the LDA documents
folder only knows what was staged. The library knows what happened next. This
service pairs all three by source URL or content hash so the UI can show every
captured file's processing status without treating any folder as a second
document store.
"""

from __future__ import annotations

import uuid
from hashlib import sha256
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.models.catalog import Document
from app.schemas.documents import WebCaptureDocument, WebCaptureSummary
from app.services.web_corpus import load_manifest

_BLOCK = 1_048_576


class WebCaptureService:
    """Report captured website and local files together with document status."""

    def __init__(self, session: Session, settings: Settings) -> None:
        self._session = session
        self._settings = settings

    def summary(self) -> WebCaptureSummary:
        """Return website captures plus local documents, each with live status."""
        manifest = load_manifest(self._settings.documents_dir.parent / "websites")
        entries = [item for item in (manifest or {}).get("documents", []) if isinstance(item, dict)]
        by_url = self._documents_by_url(entries)
        documents = [_capture(item, by_url.get(_url(item))) for item in entries]
        documents.extend(self._local_documents())
        if manifest is None and not documents:
            return WebCaptureSummary(available=False)
        return WebCaptureSummary(
            available=True,
            base=(manifest or {}).get("base"),
            fetched_at=(manifest or {}).get("fetched_at"),
            page_count=len((manifest or {}).get("pages", [])),
            document_count=len(documents),
            documents=documents,
        )

    def _local_documents(self) -> list[WebCaptureDocument]:
        """Staged LDA documents by hash, then ingested local documents not listed."""
        files = sorted(self._settings.lda_documents_dir.glob("*.pdf"))
        digests = {path: _file_sha256(path) for path in files}
        by_sha = self._documents_by_sha256(
            [digest for digest in digests.values() if digest is not None]
        )
        entries: list[WebCaptureDocument] = []
        covered: set[uuid.UUID] = set()
        for path, digest in digests.items():
            document = by_sha.get(digest) if digest is not None else None
            if document is not None:
                covered.add(document.id)
            entries.append(
                WebCaptureDocument(
                    filename=path.name,
                    heading="LDA documents",
                    status=None,
                    bytes=path.stat().st_size,
                    document_id=document.id if document is not None else None,
                    document_status=document.status if document is not None else None,
                )
            )
        entries.extend(self._ingested_local_documents(covered))
        return entries

    def _ingested_local_documents(self, covered: set[uuid.UUID]) -> list[WebCaptureDocument]:
        """Keep scanned or uploaded documents visible after their file is consumed."""
        rows = self._session.scalars(
            select(Document)
            .where(Document.source_url.is_(None), Document.archived_at.is_(None))
            .order_by(func.lower(Document.title).asc(), Document.created_at.desc())
        ).all()
        return [
            WebCaptureDocument(
                filename=row.filename,
                heading="Local documents",
                status=None,
                document_id=row.id,
                document_status=row.status,
            )
            for row in rows
            if row.id not in covered
        ]

    def _documents_by_url(self, entries: list[dict[str, Any]]) -> dict[str, Document]:
        """Map source URLs to their active document; the latest capture wins."""
        urls = [url for item in entries if (url := _url(item))]
        if not urls:
            return {}
        rows = self._session.scalars(
            select(Document)
            .where(Document.source_url.in_(urls), Document.archived_at.is_(None))
            .order_by(Document.created_at.asc())
        ).all()
        return {row.source_url: row for row in rows if row.source_url is not None}

    def _documents_by_sha256(self, digests: list[str]) -> dict[str, Document]:
        """Map content hashes to their active document; the latest ingest wins."""
        if not digests:
            return {}
        rows = self._session.scalars(
            select(Document)
            .where(Document.sha256.in_(digests), Document.archived_at.is_(None))
            .order_by(Document.created_at.asc())
        ).all()
        return {row.sha256: row for row in rows if row.sha256 is not None}


def _url(entry: dict[str, Any]) -> str:
    return str(entry.get("url") or "")


def _capture(entry: dict[str, Any], document: Document | None) -> WebCaptureDocument:
    return WebCaptureDocument(
        filename=str(entry.get("filename", "")),
        heading=str(entry.get("heading", "")),
        status=int(entry.get("status") or 0),
        bytes=entry.get("bytes"),
        document_id=document.id if document is not None else None,
        document_status=document.status if document is not None else None,
    )


def _file_sha256(path: Path) -> str | None:
    digest = sha256()
    try:
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(_BLOCK), b""):
                digest.update(block)
    except OSError:
        return None
    return digest.hexdigest()


__all__ = ["WebCaptureService"]
