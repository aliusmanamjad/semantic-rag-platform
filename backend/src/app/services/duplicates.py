from __future__ import annotations

import uuid

from sqlalchemy import Select, func, orm, select, update
from sqlalchemy.orm import Session

from app.db.enums import DecisionOutcome, DocumentStatus, DuplicateStatus, JobStep
from app.db.models.catalog import Document, DocumentVersion
from app.db.models.rag import DuplicateCandidate, DuplicateDecision
from app.schemas.duplicates import DuplicateCandidateRead, DuplicateDecisionRequest, DuplicatePage
from app.services.audit import AuditService
from rag.domain.errors import ConflictError, NotFoundError, ValidationError
from rag.ports import ProcessingQueue


class DuplicateService:
    """Read duplicate candidates and append immutable admin decisions."""

    def __init__(self, session: Session, queue: ProcessingQueue) -> None:
        self._session = session
        self._queue = queue
        self._audit = AuditService(session)

    def list(self, status: str | None, limit: int, offset: int) -> DuplicatePage:
        statement = self._candidate_query()
        if status is not None:
            try:
                parsed = DuplicateStatus(status)
            except ValueError as exc:
                raise ValidationError("Unknown duplicate status.") from exc
            statement = statement.where(DuplicateCandidate.status == parsed)
        total = self._session.scalar(select(func.count()).select_from(statement.subquery())) or 0
        rows = self._session.execute(
            statement.order_by(DuplicateCandidate.created_at.desc()).limit(limit).offset(offset)
        ).all()
        return DuplicatePage(
            items=[self._to_read(*row) for row in rows],
            total=total,
            limit=limit,
            offset=offset,
        )

    def decide(
        self, candidate_id: uuid.UUID, payload: DuplicateDecisionRequest, actor_id: uuid.UUID
    ) -> DuplicateCandidateRead:
        candidate = self._session.get(DuplicateCandidate, candidate_id)
        if candidate is None:
            raise NotFoundError("Duplicate candidate not found.")
        result = self._session.execute(
            update(DuplicateCandidate)
            .where(
                DuplicateCandidate.id == candidate.id,
                DuplicateCandidate.status == DuplicateStatus.PENDING,
            )
            .values(status=DuplicateStatus(payload.outcome.value))
        )
        if result.rowcount != 1:
            raise ConflictError("This duplicate candidate was already reviewed.")
        self._session.expire(candidate, ["status"])
        self._session.add(
            DuplicateDecision(
                candidate_id=candidate.id,
                outcome=DecisionOutcome(payload.outcome.value),
                note=payload.note,
                actor_user_id=actor_id,
            )
        )
        # Sessions are created with autoflush disabled; the decision must be
        # visible to the finalization query below.
        self._session.flush()
        enqueue_chunk = self._finalize_source(candidate.source_version_id)
        self._audit.record(
            "DUPLICATE_DECIDED",
            target_type="duplicate_candidate",
            target_id=candidate.id,
            actor_user_id=actor_id,
            metadata={"outcome": payload.outcome.value},
        )
        self._session.commit()
        if enqueue_chunk:
            self._queue.enqueue(candidate.source_version_id, JobStep.CHUNK)
        return self._to_read(*self._context(candidate))

    def _finalize_source(self, version_id: uuid.UUID) -> bool:
        """Move the source out of review once all of its candidates are decided.

        Any rejection blocks indexing; only a clean sweep of approvals clears
        the document (D-043). Documents that were never put into review keep
        their status, so historical candidates remain readable. Returns whether
        the source was cleared for chunking (B5).
        """
        version = self._session.get(DocumentVersion, version_id)
        document = self._session.get(Document, version.document_id) if version else None
        if document is None or document.status is not DocumentStatus.REVIEW_REQUIRED:
            return False
        pending = self._session.scalar(
            select(func.count()).where(
                DuplicateCandidate.source_version_id == version_id,
                DuplicateCandidate.status == DuplicateStatus.PENDING,
            )
        )
        if pending:
            return False
        outcomes = self._session.scalars(
            select(DuplicateDecision.outcome)
            .join(DuplicateCandidate, DuplicateDecision.candidate_id == DuplicateCandidate.id)
            .where(DuplicateCandidate.source_version_id == version_id)
        ).all()
        target = (
            DocumentStatus.REJECTED
            if any(outcome is DecisionOutcome.REJECTED for outcome in outcomes)
            else DocumentStatus.APPROVED
        )
        for model, record_id in ((DocumentVersion, version_id), (Document, document.id)):
            self._session.execute(
                update(model)
                .where(model.id == record_id, model.status == DocumentStatus.REVIEW_REQUIRED)
                .values(status=target)
            )
        self._session.expire(document, ["status"])
        return target is DocumentStatus.APPROVED

    def _candidate_query(
        self,
    ) -> Select[
        tuple[
            DuplicateCandidate,
            uuid.UUID,
            uuid.UUID,
            str,
            str,
            str | None,
            str | None,
        ]
    ]:
        source_version = orm.aliased(DocumentVersion)
        matched_version = orm.aliased(DocumentVersion)
        source_document = orm.aliased(Document)
        matched_document = orm.aliased(Document)
        return (
            select(
                DuplicateCandidate,
                source_document.id,
                matched_document.id,
                source_document.title,
                matched_document.title,
                source_document.source_url,
                matched_document.source_url,
            )
            .join(source_version, DuplicateCandidate.source_version_id == source_version.id)
            .join(matched_version, DuplicateCandidate.matched_version_id == matched_version.id)
            .join(source_document, source_version.document_id == source_document.id)
            .join(matched_document, matched_version.document_id == matched_document.id)
            .where(
                source_document.archived_at.is_(None),
                matched_document.archived_at.is_(None),
            )
        )

    def _context(
        self, candidate: DuplicateCandidate
    ) -> tuple[
        DuplicateCandidate,
        uuid.UUID,
        uuid.UUID,
        str,
        str,
        str | None,
        str | None,
    ]:
        return self._session.execute(
            self._candidate_query().where(DuplicateCandidate.id == candidate.id)
        ).one()

    @staticmethod
    def _to_read(
        candidate: DuplicateCandidate,
        source_document_id: uuid.UUID,
        matched_document_id: uuid.UUID,
        source_title: str,
        matched_title: str,
        source_url: str | None,
        matched_url: str | None,
    ) -> DuplicateCandidateRead:
        return DuplicateCandidateRead.model_validate(candidate).model_copy(
            update={
                "source_document_id": source_document_id,
                "matched_document_id": matched_document_id,
                "source_title": source_title,
                "matched_title": matched_title,
                "source_url": source_url,
                "matched_url": matched_url,
            }
        )
