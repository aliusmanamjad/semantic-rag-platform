"""Compare-and-set helpers for processing jobs and document stages."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Final

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session, sessionmaker

from app.db.enums import DocumentStatus, JobStatus, JobStep
from app.db.models.catalog import Document, DocumentVersion, ProcessingJob
from app.db.models.rag import Chunk, ChunkEmbedding
from rag.domain.errors import ConflictError, ProcessingError

_EXPECTED: Final[dict[JobStep, frozenset[DocumentStatus]]] = {
    JobStep.VALIDATE: frozenset({DocumentStatus.DISCOVERED, DocumentStatus.FAILED}),
    JobStep.EXTRACT: frozenset({DocumentStatus.EXTRACTING, DocumentStatus.FAILED}),
    JobStep.OCR: frozenset({DocumentStatus.OCR_PENDING, DocumentStatus.FAILED}),
    JobStep.NORMALIZE: frozenset(
        {DocumentStatus.NORMALIZING, DocumentStatus.OCR_PROCESSING, DocumentStatus.FAILED}
    ),
    JobStep.DEDUPE: frozenset({DocumentStatus.DUPLICATE_CHECK, DocumentStatus.FAILED}),
    JobStep.CHUNK: frozenset(
        {DocumentStatus.APPROVED, DocumentStatus.FAILED, DocumentStatus.CHUNKING}
    ),
    JobStep.EMBED: frozenset({DocumentStatus.EMBEDDING, DocumentStatus.FAILED}),
    JobStep.INDEX: frozenset({DocumentStatus.INDEXING, DocumentStatus.FAILED}),
}

# OCR_PENDING means "queued"; OCR_PROCESSING means a worker owns the step.
_RUNNING_STATE: Final[dict[JobStep, DocumentStatus]] = {
    JobStep.VALIDATE: DocumentStatus.VALIDATING,
    JobStep.EXTRACT: DocumentStatus.EXTRACTING,
    JobStep.OCR: DocumentStatus.OCR_PROCESSING,
    JobStep.NORMALIZE: DocumentStatus.NORMALIZING,
    JobStep.DEDUPE: DocumentStatus.DUPLICATE_CHECK,
    JobStep.CHUNK: DocumentStatus.CHUNKING,
    JobStep.EMBED: DocumentStatus.EMBEDDING,
    JobStep.INDEX: DocumentStatus.INDEXING,
}


@dataclass(frozen=True, slots=True)
class StepClaim:
    version_id: uuid.UUID
    document_id: uuid.UUID
    step: JobStep
    status: DocumentStatus
    file_path: str
    sha256: str
    title: str
    filename: str


def claim_step(factory: sessionmaker[Session], version_id: uuid.UUID, step: JobStep) -> StepClaim:
    """Claim a pending job and atomically enter the step's processing state."""
    expected = _EXPECTED[step]
    target = _RUNNING_STATE[step]
    with factory() as session:
        version = session.get(DocumentVersion, version_id)
        job = _pending_job(session, version_id, step)
        if version is None or job is None:
            raise ProcessingError("The processing job no longer exists.")
        document = session.get(Document, version.document_id)
        if document is None:
            raise ProcessingError("The document no longer exists.")
        if document.archived_at is not None:
            raise ProcessingError("Archived documents are not processed.")
        _change_status(session, version, version.status, expected, target)
        job.status = JobStatus.RUNNING
        job.started_at = datetime.now(UTC)
        session.commit()
        return StepClaim(
            version_id=version_id,
            document_id=version.document_id,
            step=step,
            status=target,
            file_path=version.file_path,
            sha256=version.sha256,
            title=document.title,
            filename=document.filename,
        )


def complete_step(
    factory: sessionmaker[Session],
    claim: StepClaim,
    *,
    next_status: DocumentStatus,
    page_count: int | None = None,
    text_sha256: str | None = None,
) -> None:
    """Finish the claimed job and move both records to the next state."""
    now = datetime.now(UTC)
    with factory() as session:
        job = _running_job(session, claim)
        job.status = JobStatus.SUCCEEDED
        job.finished_at = now
        _change_status(
            session,
            session.get(DocumentVersion, claim.version_id),
            claim.status,
            frozenset({claim.status}),
            next_status,
            page_count=page_count,
            text_sha256=text_sha256,
        )
        session.commit()


def complete_index(factory: sessionmaker[Session], claim: StepClaim, *, model_id: str) -> int:
    """Verify counts, mark INDEXED and switch the active version atomically."""
    now = datetime.now(UTC)
    with factory() as session:
        chunk_count = session.scalar(
            select(func.count()).select_from(Chunk).where(Chunk.version_id == claim.version_id)
        )
        embedding_count = session.scalar(
            select(func.count())
            .select_from(ChunkEmbedding)
            .join(Chunk, Chunk.id == ChunkEmbedding.chunk_id)
            .where(
                Chunk.version_id == claim.version_id,
                ChunkEmbedding.model_id == model_id,
            )
        )
        if not chunk_count or chunk_count != embedding_count:
            raise ProcessingError("Chunk and embedding counts do not match.")
        job = _running_job(session, claim)
        job.status = JobStatus.SUCCEEDED
        job.finished_at = now
        _change_status(
            session,
            session.get(DocumentVersion, claim.version_id),
            claim.status,
            frozenset({claim.status}),
            DocumentStatus.INDEXED,
            active_version_id=claim.version_id,
        )
        session.commit()
    return int(chunk_count)


def fail_step(factory: sessionmaker[Session], claim: StepClaim, error: Exception) -> None:
    """Record a permanent step failure without retrying it.

    The job may already be SUCCEEDED when a follow-up enqueue fails; both
    states are accepted so the original error is never masked.
    """
    code = getattr(error, "code", "PROCESSING_ERROR")
    message = str(error) or "The processing step failed."
    with factory() as session:
        job = session.scalar(
            select(ProcessingJob)
            .where(
                ProcessingJob.version_id == claim.version_id,
                ProcessingJob.step == claim.step,
                ProcessingJob.status.in_((JobStatus.RUNNING, JobStatus.SUCCEEDED)),
            )
            .order_by(ProcessingJob.attempt.desc())
        )
        if job is None:
            raise ConflictError("The claimed job no longer exists.")
        job.status = JobStatus.FAILED
        job.error_code = code
        job.error_message = message
        job.finished_at = datetime.now(UTC)
        for model, record_id in (
            (DocumentVersion, claim.version_id),
            (Document, claim.document_id),
        ):
            session.execute(
                update(model)
                .where(model.id == record_id)
                .values(status=DocumentStatus.FAILED, error_code=code, error_message=message)
            )
        session.commit()


def _pending_job(session: Session, version_id: uuid.UUID, step: JobStep) -> ProcessingJob | None:
    return session.scalar(
        select(ProcessingJob)
        .where(
            ProcessingJob.version_id == version_id,
            ProcessingJob.step == step,
            ProcessingJob.status == JobStatus.PENDING,
        )
        .order_by(ProcessingJob.attempt.desc())
    )


def _running_job(session: Session, claim: StepClaim) -> ProcessingJob:
    job = session.scalar(
        select(ProcessingJob).where(
            ProcessingJob.version_id == claim.version_id,
            ProcessingJob.step == claim.step,
            ProcessingJob.status == JobStatus.RUNNING,
        )
    )
    if job is None:
        raise ConflictError("The claimed job is no longer running.")
    return job


def _change_status(
    session: Session,
    version: DocumentVersion | None,
    current: DocumentStatus,
    expected: frozenset[DocumentStatus],
    target: DocumentStatus,
    *,
    page_count: int | None = None,
    text_sha256: str | None = None,
    active_version_id: uuid.UUID | None = None,
) -> None:
    if version is None:
        raise ProcessingError("The document version no longer exists.")
    values: dict[str, object] = {
        "status": target,
        "error_code": None,
        "error_message": None,
    }
    if page_count is not None:
        values["page_count"] = page_count
    if text_sha256 is not None:
        values["text_sha256"] = text_sha256
    result = session.execute(
        update(DocumentVersion)
        .where(
            DocumentVersion.id == version.id,
            DocumentVersion.status == current,
            DocumentVersion.status.in_(expected),
        )
        .values(**values)
    )
    if result.rowcount != 1:
        raise ConflictError("The document version changed during processing.")
    document_values: dict[str, object] = {
        "status": target,
        "error_code": None,
        "error_message": None,
        "page_count": page_count or Document.page_count,
    }
    if active_version_id is not None:
        document_values["active_version_id"] = active_version_id
    session.execute(
        update(Document)
        .where(Document.id == version.document_id, Document.status.in_(expected))
        .values(**document_values)
    )


__all__ = ["StepClaim", "claim_step", "complete_index", "complete_step", "fail_step"]
