from __future__ import annotations

import uuid
from pathlib import Path
from typing import BinaryIO

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.enums import DocumentStatus
from app.db.models.catalog import (
    Document,
    DocumentVersion,
    KnowledgeBase,
    PageExtraction,
    ProcessingJob,
)
from app.schemas.documents import (
    DocumentDetail,
    DocumentPage,
    DocumentRead,
    DocumentVersionRead,
    PageExtractionRead,
    ProcessingJobRead,
)
from app.services.access import AccessContext, visible_kb_ids
from app.services.audit import AuditService
from app.services.document_lifecycle import create_version
from rag.domain.enums import DocumentStatus as DomainStatus
from rag.domain.enums import JobStep as DomainJobStep
from rag.domain.errors import ForbiddenError, NotFoundError, ValidationError
from rag.ports import FileStore, ProcessingQueue, StoredFile
from rag.services import validate_upload


class DocumentService:
    """Upload and query operations for immutable document versions."""

    def __init__(
        self,
        settings: Settings,
        session: Session,
        file_store: FileStore,
        queue: ProcessingQueue | None = None,
    ) -> None:
        self._settings = settings
        self._session = session
        self._file_store = file_store
        self._queue = queue
        self._audit = AuditService(session)

    def list_documents(
        self,
        context: AccessContext,
        *,
        kb_id: uuid.UUID | None,
        status: str | None,
        limit: int,
        offset: int,
        include_archived: bool = False,
    ) -> DocumentPage:
        statement = select(Document).where(
            Document.kb_id.in_(visible_kb_ids(self._session, context))
        )
        if include_archived:
            if not context.is_staff:
                raise ForbiddenError("Archived documents are restricted to staff.")
        else:
            statement = statement.where(Document.archived_at.is_(None))
        if kb_id is not None:
            statement = statement.where(Document.kb_id == kb_id)
        if status is not None:
            statement = statement.where(Document.status == self._parse_status(status))
        total = self._session.scalar(select(func.count()).select_from(statement.subquery())) or 0
        rows = self._session.scalars(
            statement.order_by(Document.created_at.desc()).limit(limit).offset(offset)
        ).all()
        return DocumentPage(
            items=[DocumentRead.model_validate(row) for row in rows],
            total=total,
            limit=limit,
            offset=offset,
        )

    def upload(
        self,
        *,
        kb_id: uuid.UUID,
        filename: str,
        stream: BinaryIO,
        actor_id: uuid.UUID,
    ) -> DocumentRead:
        self._require_kb(kb_id)
        stored = self._file_store.save_stream(
            stream,
            max_bytes=self._settings.max_upload_bytes,
            chunk_bytes=self._settings.upload_chunk_kb * 1024,
        )
        validation = validate_upload(
            filename=filename,
            head=stored.head,
            size=stored.size,
            max_bytes=self._settings.max_upload_bytes,
            sha256=stored.sha256,
        )
        document, version_id = self._create_document(
            kb_id=kb_id,
            safe_filename=validation.safe_filename,
            stored=stored,
            actor_id=actor_id,
        )
        self._enqueue(version_id, DomainJobStep.VALIDATE)
        return document

    def detail(self, context: AccessContext, doc_id: uuid.UUID) -> DocumentDetail:
        document = self._visible_document(context, doc_id, include_archived=context.is_staff)
        versions = self._session.scalars(
            select(DocumentVersion)
            .where(DocumentVersion.document_id == document.id)
            .order_by(DocumentVersion.version_no)
        ).all()
        jobs = self._session.scalars(
            select(ProcessingJob)
            .where(ProcessingJob.version_id.in_([version.id for version in versions]))
            .order_by(ProcessingJob.created_at)
        ).all()
        extractions = self._session.scalars(
            select(PageExtraction)
            .where(PageExtraction.version_id.in_([version.id for version in versions]))
            .order_by(PageExtraction.page_no)
        ).all()
        return DocumentDetail(
            document=DocumentRead.model_validate(document),
            versions=[DocumentVersionRead.model_validate(row) for row in versions],
            jobs=[ProcessingJobRead.model_validate(row) for row in jobs],
            page_extractions=[
                PageExtractionRead(
                    page_no=row.page_no,
                    page_class=row.page_class,
                    method=row.method,
                    char_count=row.char_count,
                    ocr_engine=row.ocr_engine,
                    ocr_version=row.ocr_version,
                )
                for row in extractions
            ],
        )

    def versions(self, context: AccessContext, doc_id: uuid.UUID) -> list[DocumentVersionRead]:
        document = self._visible_document(context, doc_id, include_archived=context.is_staff)
        rows = self._session.scalars(
            select(DocumentVersion)
            .where(DocumentVersion.document_id == document.id)
            .order_by(DocumentVersion.version_no)
        ).all()
        return [DocumentVersionRead.model_validate(row) for row in rows]

    def jobs(self, context: AccessContext, doc_id: uuid.UUID) -> list[ProcessingJobRead]:
        document = self._visible_document(context, doc_id, include_archived=context.is_staff)
        rows = self._session.scalars(
            select(ProcessingJob)
            .where(
                ProcessingJob.version_id.in_(
                    select(DocumentVersion.id).where(DocumentVersion.document_id == document.id)
                )
            )
            .order_by(ProcessingJob.created_at)
        ).all()
        return [ProcessingJobRead.model_validate(row) for row in rows]

    def _visible_document(
        self, context: AccessContext, doc_id: uuid.UUID, *, include_archived: bool = False
    ) -> Document:
        if include_archived and not context.is_staff:
            raise ForbiddenError("Archived documents are restricted to staff.")
        statement = select(Document).where(
            Document.id == doc_id,
            Document.kb_id.in_(visible_kb_ids(self._session, context)),
        )
        if not include_archived:
            statement = statement.where(Document.archived_at.is_(None))
        document = self._session.scalar(statement)
        if document is None:
            raise NotFoundError("Document not found.")
        return document

    def _require_kb(self, kb_id: uuid.UUID) -> None:
        if self._session.get(KnowledgeBase, kb_id) is None:
            raise ValidationError("Knowledge base does not exist.")

    @staticmethod
    def _parse_status(value: str) -> DocumentStatus:
        try:
            return DocumentStatus(DomainStatus(value).value)
        except ValueError as exc:
            raise ValidationError("Unknown document status.") from exc

    def _enqueue(self, version_id: uuid.UUID, step: DomainJobStep) -> None:
        if self._queue is not None:
            self._queue.enqueue(version_id, step)

    def _create_document(
        self,
        *,
        kb_id: uuid.UUID,
        safe_filename: str,
        stored: StoredFile,
        actor_id: uuid.UUID,
    ) -> tuple[DocumentRead, uuid.UUID]:
        document = Document(
            kb_id=kb_id,
            title=Path(safe_filename).stem[:300],
            filename=safe_filename,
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
            metadata={"sha256": stored.sha256, "duplicate_file": stored.already_present},
        )
        self._session.commit()
        return DocumentRead.model_validate(document), version.id
