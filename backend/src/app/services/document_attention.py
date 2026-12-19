"""Reviewer attention queues for OCR work and failed processing jobs."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.enums import DocumentStatus, JobStatus, PageClass
from app.db.models.catalog import Document, DocumentVersion, PageExtraction, ProcessingJob
from app.schemas.documents import (
    FailedJobItem,
    FailedJobPage,
    OcrAttentionItem,
    OcrAttentionPage,
)

_OCR_CLASSES = (PageClass.OCR_REQUIRED, PageClass.UNCERTAIN)


class DocumentAttentionService:
    """Read-only queues that let reviewers act on documents needing attention."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def ocr(self, limit: int, offset: int) -> OcrAttentionPage:
        """Group OCR-required pages by version so one row maps to one document."""
        grouped = (
            select(
                Document.id.label("document_id"),
                Document.title.label("document_title"),
                DocumentVersion.id.label("version_id"),
                DocumentVersion.version_no.label("version_no"),
                Document.status.label("document_status"),
                DocumentVersion.status.label("version_status"),
                DocumentVersion.page_count.label("page_count"),
                Document.source_url.label("source_url"),
                DocumentVersion.created_at.label("created_at"),
                func.count(PageExtraction.id).label("ocr_pages"),
                func.array_agg(PageExtraction.page_no).label("page_numbers"),
            )
            .join(DocumentVersion, DocumentVersion.document_id == Document.id)
            .join(PageExtraction, PageExtraction.version_id == DocumentVersion.id)
            .where(
                PageExtraction.page_class.in_(_OCR_CLASSES),
                Document.archived_at.is_(None),
            )
            .group_by(
                Document.id,
                Document.title,
                DocumentVersion.id,
                DocumentVersion.version_no,
                Document.status,
                DocumentVersion.status,
                DocumentVersion.page_count,
                Document.source_url,
                DocumentVersion.created_at,
            )
            .subquery()
        )
        total = self._session.scalar(select(func.count()).select_from(grouped)) or 0
        rows = self._session.execute(
            select(grouped)
            .order_by(grouped.c.created_at.desc(), grouped.c.version_no.desc())
            .limit(limit)
            .offset(offset)
        ).all()
        return OcrAttentionPage(
            items=[
                OcrAttentionItem(
                    document_id=row.document_id,
                    document_title=row.document_title,
                    version_id=row.version_id,
                    version_no=row.version_no,
                    document_status=DocumentStatus(row.document_status),
                    version_status=DocumentStatus(row.version_status),
                    page_count=row.page_count,
                    ocr_pages=row.ocr_pages,
                    page_numbers=sorted(int(page) for page in (row.page_numbers or [])),
                    source_url=row.source_url,
                    created_at=row.created_at,
                )
                for row in rows
            ],
            total=total,
            limit=limit,
            offset=offset,
        )

    def failed_jobs(self, limit: int, offset: int) -> FailedJobPage:
        """Show the latest failed attempt per version and step for failed versions."""
        ranked = (
            select(
                ProcessingJob.id.label("job_id"),
                Document.id.label("document_id"),
                Document.title.label("document_title"),
                DocumentVersion.id.label("version_id"),
                DocumentVersion.version_no.label("version_no"),
                ProcessingJob.step.label("step"),
                ProcessingJob.attempt.label("attempt"),
                ProcessingJob.error_code.label("error_code"),
                ProcessingJob.error_message.label("error_message"),
                ProcessingJob.finished_at.label("finished_at"),
                Document.source_url.label("source_url"),
                func.row_number()
                .over(
                    partition_by=(ProcessingJob.version_id, ProcessingJob.step),
                    order_by=ProcessingJob.attempt.desc(),
                )
                .label("attempt_rank"),
            )
            .join(DocumentVersion, DocumentVersion.id == ProcessingJob.version_id)
            .join(Document, Document.id == DocumentVersion.document_id)
            .where(
                ProcessingJob.status == JobStatus.FAILED,
                DocumentVersion.status == DocumentStatus.FAILED,
                Document.archived_at.is_(None),
            )
            .subquery()
        )
        current = select(ranked).where(ranked.c.attempt_rank == 1).subquery()
        total = self._session.scalar(select(func.count()).select_from(current)) or 0
        rows = self._session.execute(
            select(current)
            .order_by(current.c.finished_at.desc().nullslast(), current.c.job_id)
            .limit(limit)
            .offset(offset)
        ).all()
        return FailedJobPage(
            items=[
                FailedJobItem(
                    job_id=row.job_id,
                    document_id=row.document_id,
                    document_title=row.document_title,
                    version_id=row.version_id,
                    version_no=row.version_no,
                    step=row.step,
                    attempt=row.attempt,
                    error_code=row.error_code,
                    error_message=row.error_message,
                    finished_at=row.finished_at,
                    source_url=row.source_url,
                )
                for row in rows
            ],
            total=total,
            limit=limit,
            offset=offset,
        )


__all__ = ["DocumentAttentionService"]
