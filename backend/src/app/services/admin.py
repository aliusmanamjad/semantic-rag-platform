from __future__ import annotations

import uuid

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.enums import DocumentStatus, JobStatus, PageClass
from app.db.models.audit import AuditLog
from app.db.models.auth import User
from app.db.models.catalog import Document, PageExtraction, ProcessingJob
from app.db.models.rag import Chunk, ChunkEmbedding, DuplicateCandidate
from app.schemas.admin import AdminStats, AuditLogPage, AuditLogRead, UserPage, UserPatch
from app.schemas.auth import UserRead
from app.services.audit import AuditService
from rag.domain.enums import DocumentStatus as DomainStatus
from rag.domain.errors import NotFoundError, ValidationError
from rag.domain.lifecycle import is_pending


class AdminService:
    """Aggregates and administrative user management."""

    def __init__(self, settings: Settings, session: Session) -> None:
        self._settings = settings
        self._session = session
        self._audit = AuditService(session)

    def stats(self) -> AdminStats:
        pending = [DocumentStatus(status.value) for status in DomainStatus if is_pending(status)]
        recent = self._session.scalars(
            select(AuditLog)
            .order_by(AuditLog.created_at.desc())
            .limit(self._settings.admin_recent_activity_limit)
        ).all()
        return AdminStats(
            documents_total=self._count(select(Document.id).where(Document.archived_at.is_(None))),
            documents_indexed=self._count(
                select(Document.id).where(
                    Document.status == DocumentStatus.INDEXED,
                    Document.archived_at.is_(None),
                )
            ),
            documents_pending=self._count(
                select(Document.id).where(
                    Document.status.in_(pending),
                    Document.archived_at.is_(None),
                )
            ),
            ocr_required=self._count(
                select(PageExtraction.id).where(PageExtraction.page_class == PageClass.OCR_REQUIRED)
            ),
            duplicate_candidates=self._count(select(DuplicateCandidate.id)),
            failed_jobs=self._count(
                select(ProcessingJob.id).where(ProcessingJob.status == JobStatus.FAILED)
            ),
            chunks=self._count(select(Chunk.id)),
            embeddings=self._count(select(ChunkEmbedding.chunk_id)),
            recent_activity=[AuditLogRead.model_validate(row) for row in recent],
        )

    def users(self, limit: int, offset: int) -> UserPage:
        total = self._count(select(User.id))
        rows = self._session.scalars(
            select(User).order_by(User.created_at.desc()).limit(limit).offset(offset)
        ).all()
        return UserPage(
            items=[UserRead.model_validate(row) for row in rows],
            total=total,
            limit=limit,
            offset=offset,
        )

    def update_user(self, user_id: uuid.UUID, payload: UserPatch, actor_id: uuid.UUID) -> UserRead:
        user = self._session.get(User, user_id)
        if user is None:
            raise NotFoundError("User not found.")
        if user_id == actor_id:
            role_changed = payload.role is not None and payload.role != user.role
            disabled = payload.is_active is False
            if role_changed or disabled:
                raise ValidationError("Administrators cannot change their own access.")
        if payload.role is not None:
            user.role = payload.role
        if payload.is_active is not None:
            user.is_active = payload.is_active
        self._audit.record(
            "USER_UPDATED",
            target_type="user",
            target_id=user.id,
            actor_user_id=actor_id,
            metadata=payload.model_dump(mode="json", exclude_none=True),
        )
        self._session.commit()
        return UserRead.model_validate(user)

    def audit_logs(
        self,
        limit: int,
        offset: int,
        *,
        action: str | None = None,
        target: str | None = None,
    ) -> AuditLogPage:
        conditions = []
        if action is not None:
            conditions.append(AuditLog.action == action)
        if target is not None:
            conditions.append(AuditLog.target_type == target)
        total_statement: Select[object] = select(AuditLog.id)
        rows_statement = select(AuditLog)
        if conditions:
            total_statement = total_statement.where(*conditions)
            rows_statement = rows_statement.where(*conditions)
        total = self._count(total_statement)
        rows = self._session.scalars(
            rows_statement.order_by(AuditLog.created_at.desc()).limit(limit).offset(offset)
        ).all()
        return AuditLogPage(
            items=[AuditLogRead.model_validate(row) for row in rows],
            total=total,
            limit=limit,
            offset=offset,
        )

    def _count(self, statement: Select[object]) -> int:
        return self._session.scalar(select(func.count()).select_from(statement.subquery())) or 0
