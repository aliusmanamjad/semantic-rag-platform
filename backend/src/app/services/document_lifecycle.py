"""Database helpers for creating immutable versions and their pending jobs."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.enums import DocumentStatus, JobStatus, JobStep
from app.db.models.catalog import DocumentVersion, ProcessingJob
from rag.domain.enums import JobStep as DomainJobStep

_STEPS = tuple(JobStep)
_DOMAIN_STEPS = tuple(DomainJobStep)


def next_version_number(session: Session, document_id: uuid.UUID) -> int:
    current = session.scalar(
        select(func.max(DocumentVersion.version_no)).where(
            DocumentVersion.document_id == document_id
        )
    )
    return 1 if current is None else current + 1


def create_version(
    session: Session,
    *,
    document_id: uuid.UUID,
    sha256: str,
    file_path: str,
) -> DocumentVersion:
    version = DocumentVersion(
        document_id=document_id,
        version_no=next_version_number(session, document_id),
        status=DocumentStatus.DISCOVERED,
        sha256=sha256,
        file_path=file_path,
    )
    session.add(version)
    session.flush()
    for step in _STEPS:
        session.add(
            ProcessingJob(
                version_id=version.id,
                step=step,
                status=JobStatus.PENDING,
                attempt=1,
            )
        )
    return version


def create_retry_job(session: Session, *, version_id: uuid.UUID, step: JobStep) -> ProcessingJob:
    current = session.scalar(
        select(func.max(ProcessingJob.attempt)).where(
            ProcessingJob.version_id == version_id,
            ProcessingJob.step == step,
        )
    )
    job = ProcessingJob(
        version_id=version_id,
        step=step,
        status=JobStatus.PENDING,
        attempt=1 if current is None else current + 1,
    )
    session.add(job)
    session.flush()
    return job


def domain_step(step: JobStep) -> DomainJobStep:
    """Map an ORM step to the framework-free lifecycle value."""
    return DomainJobStep(step.value)


def all_steps() -> tuple[JobStep, ...]:
    return _STEPS


def assert_step_coverage() -> None:
    """Fail fast if ORM and domain step enumerations drift apart."""
    if [step.value for step in _STEPS] != [step.value for step in _DOMAIN_STEPS]:
        raise RuntimeError("Job step enumerations are out of sync.")
