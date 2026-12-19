"""Turn a captured website corpus into ordinary, fully processed documents.

Every captured page becomes its own text document and every downloaded file its
own PDF document. Both then follow the same VALIDATE -> ... -> INDEX pipeline as
an upload, so the documents grid and retrieval see no special cases.
"""

from __future__ import annotations

import io
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.enums import DocumentStatus, JobStep
from app.db.models.catalog import Document, KnowledgeBase
from app.schemas.documents import WebIngestResult
from app.services.audit import AuditService
from app.services.document_lifecycle import create_version
from app.services.web_corpus import load_manifest
from rag.domain.errors import ConflictError, ValidationError
from rag.domain.files import has_pdf_signature, sanitize_filename, sha256_bytes
from rag.ports import FileStore, ProcessingQueue


@dataclass(frozen=True, slots=True)
class _Candidate:
    """One capture ready to be registered, independent of its format."""

    payload: bytes
    filename: str
    title: str
    source_url: str
    suffix: str


class WebCorpusIngestor:
    """Register captured pages and downloaded files as queued documents."""

    def __init__(
        self,
        settings: Settings,
        session: Session,
        file_store: FileStore,
        queue: ProcessingQueue | None,
    ) -> None:
        self._settings = settings
        self._session = session
        self._file_store = file_store
        self._queue = queue
        self._audit = AuditService(session)

    def ingest(self, kb_id: uuid.UUID, actor_id: uuid.UUID) -> WebIngestResult:
        output = self._settings.documents_dir.parent / "websites"
        manifest = load_manifest(output)
        if manifest is None:
            raise ConflictError("No website capture was found; run the crawler first.")
        self._require_kb(kb_id)
        known = set(
            self._session.scalars(
                select(Document.sha256).where(Document.kb_id == kb_id, Document.sha256.is_not(None))
            ).all()
        )
        # A capture whose text changed keeps its document and gains a version,
        # so provenance stays attached to one stable source URL.
        by_url = self._documents_by_url(kb_id)
        pages_queued = 0
        documents_queued = 0
        updated = 0
        skipped = 0
        for candidate in self._candidates(output, manifest):
            data = candidate.payload
            digest = sha256_bytes(data)
            if digest in known:
                skipped += 1
                continue
            existing = by_url.get(candidate.source_url)
            if existing is not None:
                self._reingest(existing, actor_id, candidate)
                updated += 1
                known.add(digest)
                continue
            if not self._register(kb_id, actor_id, candidate, digest):
                skipped += 1
                continue
            known.add(digest)
            if candidate.suffix == ".pdf":
                documents_queued += 1
            else:
                pages_queued += 1
        return WebIngestResult(
            pages_queued=pages_queued,
            documents_queued=documents_queued,
            updated=updated,
            skipped=skipped,
        )

    def _documents_by_url(self, kb_id: uuid.UUID) -> dict[str, Document]:
        """Map active source URLs to their document; latest capture wins."""
        rows = self._session.scalars(
            select(Document)
            .where(
                Document.kb_id == kb_id,
                Document.source_url.is_not(None),
                Document.archived_at.is_(None),
            )
            .order_by(Document.created_at.asc())
        ).all()
        return {row.source_url: row for row in rows if row.source_url is not None}

    def _candidates(self, output: Path, manifest: dict[str, Any]) -> list[_Candidate]:
        candidates: list[_Candidate] = []
        for entry in manifest.get("pages", []):
            if not isinstance(entry, dict):
                continue
            relative = entry.get("text")
            url = entry.get("url")
            if not isinstance(relative, str) or not isinstance(url, str):
                continue
            text = self._read(output / relative)
            if text is None or len(text.strip()) < self._settings.min_chars_per_page:
                continue
            slug = str(entry.get("slug") or "page")
            title = _page_title(entry)
            candidates.append(
                _Candidate(
                    payload=text.encode("utf-8"),
                    filename=sanitize_filename(f"{slug}.txt"),
                    title=title[:300],
                    source_url=url,
                    suffix=".txt",
                )
            )
        for entry in manifest.get("documents", []):
            if not isinstance(entry, dict) or int(entry.get("status") or 0) != 200:
                continue
            relative = entry.get("path")
            url = entry.get("url")
            filename = str(entry.get("filename") or "")
            if not isinstance(relative, str) or not isinstance(url, str):
                continue
            if not filename.lower().endswith(".pdf"):
                continue
            data = self._read_bytes(output / relative)
            if data is None or not has_pdf_signature(data[:5]):
                continue
            candidates.append(
                _Candidate(
                    payload=data,
                    filename=sanitize_filename(filename),
                    title=Path(filename).stem[:300],
                    source_url=url,
                    suffix=".pdf",
                )
            )
        return candidates

    def _register(
        self,
        kb_id: uuid.UUID,
        actor_id: uuid.UUID,
        candidate: _Candidate,
        digest: str,
    ) -> bool:
        stored = self._file_store.save_stream(
            io.BytesIO(candidate.payload),
            max_bytes=self._settings.max_upload_bytes,
            chunk_bytes=self._settings.upload_chunk_kb * 1024,
            suffix=candidate.suffix,
        )
        document = Document(
            kb_id=kb_id,
            title=candidate.title,
            filename=candidate.filename,
            source_url=candidate.source_url,
            status=DocumentStatus.DISCOVERED,
            sha256=stored.sha256,
        )
        self._session.add(document)
        self._session.flush()
        version = create_version(
            self._session,
            document_id=document.id,
            sha256=stored.sha256,
            file_path=stored.relative_path,
        )
        self._audit.record(
            "DOCUMENT_DISCOVERED",
            target_type="document",
            target_id=document.id,
            actor_user_id=actor_id,
            metadata={
                "sha256": digest,
                "source": "web",
                "source_url": candidate.source_url,
                "stored_path": stored.relative_path,
            },
        )
        self._session.commit()
        if self._queue is not None:
            self._queue.enqueue(version.id, JobStep.VALIDATE)
        return True

    def _reingest(
        self,
        document: Document,
        actor_id: uuid.UUID,
        candidate: _Candidate,
    ) -> None:
        """Create a new immutable version for an already known source URL."""
        stored = self._file_store.save_stream(
            io.BytesIO(candidate.payload),
            max_bytes=self._settings.max_upload_bytes,
            chunk_bytes=self._settings.upload_chunk_kb * 1024,
            suffix=candidate.suffix,
        )
        version = create_version(
            self._session,
            document_id=document.id,
            sha256=stored.sha256,
            file_path=stored.relative_path,
        )
        document.status = DocumentStatus.DISCOVERED
        document.sha256 = stored.sha256
        document.error_code = None
        document.error_message = None
        self._audit.record(
            "DOCUMENT_REINGESTED",
            target_type="document",
            target_id=document.id,
            actor_user_id=actor_id,
            metadata={
                "sha256": stored.sha256,
                "source": "web",
                "source_url": candidate.source_url,
                "version_id": str(version.id),
                "version_no": version.version_no,
            },
        )
        self._session.commit()
        if self._queue is not None:
            self._queue.enqueue(version.id, JobStep.VALIDATE)

    def _require_kb(self, kb_id: uuid.UUID) -> None:
        if self._session.get(KnowledgeBase, kb_id) is None:
            raise ValidationError("Knowledge base does not exist.")

    @staticmethod
    def _read(path: Path) -> str | None:
        try:
            return path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError):
            return None

    @staticmethod
    def _read_bytes(path: Path) -> bytes | None:
        try:
            return path.read_bytes()
        except OSError:
            return None


def _page_title(entry: dict[str, Any]) -> str:
    """Prefer a specific page heading over the site-wide title."""
    title = str(entry.get("title") or "").strip()
    headings = [str(item).strip() for item in entry.get("headings") or [] if str(item).strip()]
    if headings and (not title or title.lower() == "lahore development authority"):
        return headings[0]
    return title or (headings[0] if headings else str(entry.get("slug") or "page"))


__all__ = ["WebCorpusIngestor"]
