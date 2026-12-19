"""Administrative document actions: reprocess, retry and inbox discovery."""

from __future__ import annotations

import os
import time
import uuid
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import select, update

from app.db.enums import DocumentStatus, JobStatus, JobStep
from app.db.models.catalog import Document, DocumentVersion, KnowledgeBase, ProcessingJob
from app.schemas.documents import DocumentRead, InboxScanResult
from app.services.document_lifecycle import (
    all_steps,
    create_retry_job,
    create_version,
    domain_step,
)
from app.services.documents import DocumentService
from rag.domain.errors import ConflictError, NotFoundError, ValidationError
from rag.domain.files import sanitize_filename
from rag.domain.lifecycle import retry_state
from rag.services import validate_upload


class DocumentLifecycleService(DocumentService):
    """DocumentService plus the admin-triggered lifecycle transitions."""

    def archive(self, doc_id: uuid.UUID, actor_id: uuid.UUID) -> DocumentRead:
        """Soft-delete a document without touching its originals or versions."""
        return self._set_archive_state(doc_id, actor_id, archived=True)

    def restore(self, doc_id: uuid.UUID, actor_id: uuid.UUID) -> DocumentRead:
        """Return an archived document to its prior processing state."""
        return self._set_archive_state(doc_id, actor_id, archived=False)

    def reprocess(self, doc_id: uuid.UUID, actor_id: uuid.UUID) -> DocumentRead:
        document = self._session.get(Document, doc_id)
        if document is None:
            raise NotFoundError("Document not found.")
        if document.archived_at is not None:
            raise ConflictError("Restore the document before reprocessing it.")
        latest = self._latest_version(doc_id)
        self._compare_and_set(
            Document,
            document.id,
            "status",
            document.status,
            DocumentStatus.DISCOVERED,
        )
        version = create_version(
            self._session,
            document_id=document.id,
            sha256=latest.sha256,
            file_path=latest.file_path,
        )
        self._audit.record(
            "DOCUMENT_REPROCESSED",
            target_type="document",
            target_id=document.id,
            actor_user_id=actor_id,
            metadata={
                "version_id": str(version.id),
                "version_no": version.version_no,
                "sha256": version.sha256,
                "source_url": document.source_url,
            },
        )
        self._session.commit()
        self._enqueue(version.id, JobStep.VALIDATE)
        self._session.refresh(document)
        return DocumentRead.model_validate(document)

    def retry(self, doc_id: uuid.UUID, actor_id: uuid.UUID) -> DocumentRead:
        document = self._session.get(Document, doc_id)
        if document is None:
            raise NotFoundError("Document not found.")
        if document.archived_at is not None:
            raise ConflictError("Restore the document before retrying it.")
        if document.status != DocumentStatus.FAILED:
            raise ConflictError("Only a failed document can be retried.")
        # A first-upload failure has no active version yet; retry its only version.
        version_id = document.active_version_id or self._latest_version(document.id).id
        failed_job = self._session.scalar(
            select(ProcessingJob)
            .where(
                ProcessingJob.version_id == version_id,
                ProcessingJob.status == JobStatus.FAILED,
            )
            .order_by(ProcessingJob.attempt.desc())
        )
        if failed_job is None:
            raise ConflictError("No failed processing step was recorded.")
        # INDEX verifies embedding counts; a failed INDEX must rebuild them via EMBED.
        retry_step = JobStep.EMBED if failed_job.step is JobStep.INDEX else failed_job.step
        target = retry_state(domain_step(retry_step))
        target_status = DocumentStatus(target.value)
        self._compare_and_set(
            DocumentVersion,
            version_id,
            "status",
            DocumentStatus.FAILED,
            target_status,
        )
        self._compare_and_set(Document, document.id, "status", DocumentStatus.FAILED, target_status)
        self._ensure_pending_jobs(version_id, retry_step)
        self._audit.record(
            "DOCUMENT_RETRIED",
            target_type="document",
            target_id=document.id,
            actor_user_id=actor_id,
            metadata={"step": retry_step.value, "failed_step": failed_job.step.value},
        )
        self._session.commit()
        self._enqueue(version_id, retry_step)
        self._session.refresh(document)
        return DocumentRead.model_validate(document)

    def _ensure_pending_jobs(self, version_id: uuid.UUID, start: JobStep) -> None:
        """Re-create consumed jobs from `start` onward so the hand-off can continue."""
        steps = all_steps()
        for step in steps[steps.index(start) :]:
            pending = self._session.scalar(
                select(ProcessingJob.id).where(
                    ProcessingJob.version_id == version_id,
                    ProcessingJob.step == step,
                    ProcessingJob.status == JobStatus.PENDING,
                )
            )
            if pending is None:
                create_retry_job(self._session, version_id=version_id, step=step)

    def scan_inbox(self, actor_id: uuid.UUID, kb_id: uuid.UUID | None = None) -> InboxScanResult:
        if kb_id is None:
            kb = self._session.scalar(
                select(KnowledgeBase).where(
                    KnowledgeBase.name == self._settings.inbox_default_kb_name
                )
            )
        else:
            kb = self._session.get(KnowledgeBase, kb_id)
        if kb is None:
            raise ConflictError("The configured inbox knowledge base does not exist.")
        self._settings.processing_dir.mkdir(parents=True, exist_ok=True)
        self._settings.lda_documents_dir.mkdir(parents=True, exist_ok=True)
        now = time.time()
        sources = [
            *sorted(self._settings.inbox_dir.glob("*.pdf")),
            *sorted(self._settings.lda_documents_dir.glob("*.pdf")),
        ]
        accepted = [
            self._ingest_inbox_file(source, kb.id, actor_id)
            for source in sources
            if now - source.stat().st_mtime >= self._settings.inbox_min_file_age_sec
        ]
        return InboxScanResult(
            enqueued=sum(1 for ok in accepted if ok), rejected=sum(1 for ok in accepted if not ok)
        )

    def _ingest_inbox_file(self, source: Path, kb_id: uuid.UUID, actor_id: uuid.UUID) -> bool:
        """Stage, validate and enqueue one inbox PDF; the source is never destroyed.

        Returns False when the file is quarantined as invalid. Any other error
        restores the file to its source folder and propagates.
        """
        staged = self._settings.processing_dir / f"{uuid.uuid4()}-{source.name}"
        os.replace(source, staged)
        try:
            with staged.open("rb") as stream:
                stored = self._file_store.save_stream(
                    stream,
                    max_bytes=self._settings.max_upload_bytes,
                    chunk_bytes=self._settings.upload_chunk_kb * 1024,
                )
            validation = validate_upload(
                filename=sanitize_filename(source.name),
                head=stored.head,
                size=stored.size,
                max_bytes=self._settings.max_upload_bytes,
                sha256=stored.sha256,
            )
            _document, version_id = self._create_document(
                kb_id=kb_id,
                safe_filename=validation.safe_filename,
                stored=stored,
                actor_id=actor_id,
            )
            self._enqueue(version_id, JobStep.VALIDATE)
        except ValidationError:
            self._quarantine(staged, source.name)
            return False
        except BaseException:
            os.replace(staged, source)
            raise
        staged.unlink(missing_ok=True)
        return True

    def _quarantine(self, staged: Path, name: str) -> None:
        """Keep an invalid inbox file for inspection instead of deleting it."""
        self._settings.rejected_dir.mkdir(parents=True, exist_ok=True)
        target = self._settings.rejected_dir / f"{uuid.uuid4().hex[:8]}-{sanitize_filename(name)}"
        os.replace(staged, target)

    def _set_archive_state(
        self, doc_id: uuid.UUID, actor_id: uuid.UUID, *, archived: bool
    ) -> DocumentRead:
        document = self._session.get(Document, doc_id)
        if document is None:
            raise NotFoundError("Document not found.")
        archived_at = document.archived_at
        if archived and archived_at is not None:
            raise ConflictError("The document is already archived.")
        if not archived and archived_at is None:
            raise ConflictError("The document is not archived.")
        now = datetime.now(UTC)
        if archived:
            statement = (
                update(Document)
                .where(Document.id == doc_id, Document.archived_at.is_(None))
                .values(archived_at=now, archived_by=actor_id)
            )
            action = "DOCUMENT_ARCHIVED"
            metadata: dict[str, object] = {
                "archived_at": now.isoformat(),
                "status": document.status.value,
                "sha256": document.sha256,
                "source_url": document.source_url,
            }
        else:
            statement = (
                update(Document)
                .where(Document.id == doc_id, Document.archived_at.is_not(None))
                .values(archived_at=None, archived_by=None)
            )
            action = "DOCUMENT_RESTORED"
            metadata = {
                "restored_at": now.isoformat(),
                "status": document.status.value,
                "sha256": document.sha256,
                "source_url": document.source_url,
            }
        result = self._session.execute(statement)
        if result.rowcount != 1:
            raise ConflictError("The document changed; retry the operation.")
        self._audit.record(
            action,
            target_type="document",
            target_id=doc_id,
            actor_user_id=actor_id,
            metadata=metadata,
        )
        self._session.commit()
        self._session.refresh(document)
        return DocumentRead.model_validate(document)

    def _latest_version(self, doc_id: uuid.UUID) -> DocumentVersion:
        version = self._session.scalar(
            select(DocumentVersion)
            .where(DocumentVersion.document_id == doc_id)
            .order_by(DocumentVersion.version_no.desc())
        )
        if version is None:
            raise ConflictError("The document has no versions.")
        return version

    def _compare_and_set(
        self,
        model: type[Document] | type[DocumentVersion],
        record_id: uuid.UUID,
        field: str,
        expected: DocumentStatus,
        target: DocumentStatus,
    ) -> None:
        column = getattr(model, field)
        result = self._session.execute(
            update(model).where(model.id == record_id, column == expected).values({field: target})
        )
        if result.rowcount != 1:
            raise ConflictError("The document changed; retry the operation.")
