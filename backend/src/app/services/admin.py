from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import Select, cast, delete, func, select, true
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.enums import (
    DocumentStatus,
    DuplicateStatus,
    JobStatus,
    MessageRole,
    MessageStatus,
    PageClass,
)
from app.db.models.audit import AuditLog
from app.db.models.auth import User, UserKbAccess
from app.db.models.catalog import (
    Document,
    DocumentVersion,
    KnowledgeBase,
    PageExtraction,
    ProcessingJob,
)
from app.db.models.chat import Conversation, Message
from app.db.models.config import ConfigOverride
from app.db.models.rag import Chunk, ChunkEmbedding, DuplicateCandidate
from app.schemas.admin import (
    AdminStats,
    AuditLogPage,
    AuditLogRead,
    ConfigPatch,
    ConfigSummary,
    QueriedDocument,
    UserKbAccessRead,
    UserPage,
    UserPatch,
)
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
        active_since = datetime.now(UTC) - timedelta(minutes=self._settings.chat_active_window_min)
        aggregates: dict[str, Select[object]] = {
            "documents_total": select(func.count())
            .select_from(Document)
            .where(Document.archived_at.is_(None)),
            "documents_indexed": select(func.count())
            .select_from(Document)
            .join(DocumentVersion, DocumentVersion.id == Document.active_version_id)
            .where(
                DocumentVersion.status == DocumentStatus.INDEXED,
                Document.archived_at.is_(None),
            ),
            "documents_pending": select(func.count())
            .select_from(Document)
            .where(Document.status.in_(pending), Document.archived_at.is_(None)),
            "ocr_required": select(func.count())
            .select_from(PageExtraction)
            .join(DocumentVersion, DocumentVersion.id == PageExtraction.version_id)
            .join(Document, Document.id == DocumentVersion.document_id)
            .where(
                PageExtraction.page_class == PageClass.OCR_REQUIRED,
                Document.archived_at.is_(None),
            ),
            "duplicate_candidates": select(func.count())
            .select_from(DuplicateCandidate)
            .where(DuplicateCandidate.status == DuplicateStatus.PENDING),
            "failed_jobs": select(func.count())
            .select_from(ProcessingJob)
            .join(DocumentVersion, DocumentVersion.id == ProcessingJob.version_id)
            .join(Document, Document.id == DocumentVersion.document_id)
            .where(
                ProcessingJob.status == JobStatus.FAILED,
                DocumentVersion.status == DocumentStatus.FAILED,
                Document.archived_at.is_(None),
            ),
            "chunks": select(func.count()).select_from(Chunk),
            "embeddings": select(func.count()).select_from(ChunkEmbedding),
            "conversations_total": select(func.count()).select_from(Conversation),
            "conversations_active": select(
                func.count(func.distinct(Message.conversation_id))
            ).where(Message.created_at >= active_since),
            "chat_users": select(
                func.count(func.distinct(Conversation.owner_user_id))
                + func.count(func.distinct(Conversation.public_session_id))
            ),
            "messages_total": select(func.count()).select_from(Message),
            "assistant_messages": select(func.count())
            .select_from(Message)
            .where(Message.role == MessageRole.ASSISTANT),
            "incomplete_messages": select(func.count())
            .select_from(Message)
            .where(Message.status == MessageStatus.INCOMPLETE),
            "answers_with_sources": select(func.count())
            .select_from(Message)
            .where(Message.role == MessageRole.ASSISTANT, Message.sources.is_not(None)),
            "average_latency_ms": select(func.avg(Message.latency_ms)),
            "average_first_token_ms": select(func.avg(Message.first_token_ms)),
        }
        # One round trip for every aggregate instead of ~17 separate count queries.
        values = (
            self._session.execute(
                select(
                    *(
                        statement.scalar_subquery().label(name)
                        for name, statement in aggregates.items()
                    )
                )
            )
            .mappings()
            .one()
        )
        recent = self._session.scalars(
            select(AuditLog)
            .order_by(AuditLog.created_at.desc())
            .limit(self._settings.admin_recent_activity_limit)
        ).all()
        return AdminStats(
            documents_total=int(values["documents_total"]),
            documents_indexed=int(values["documents_indexed"]),
            documents_pending=int(values["documents_pending"]),
            ocr_required=int(values["ocr_required"]),
            duplicate_candidates=int(values["duplicate_candidates"]),
            failed_jobs=int(values["failed_jobs"]),
            chunks=int(values["chunks"]),
            embeddings=int(values["embeddings"]),
            conversations_total=int(values["conversations_total"]),
            conversations_active=int(values["conversations_active"]),
            chat_users=int(values["chat_users"]),
            messages_total=int(values["messages_total"]),
            assistant_messages=int(values["assistant_messages"]),
            incomplete_messages=int(values["incomplete_messages"]),
            answers_with_sources=int(values["answers_with_sources"]),
            average_latency_ms=_rounded(values["average_latency_ms"]),
            average_first_token_ms=_rounded(values["average_first_token_ms"]),
            top_documents=self._top_documents(),
            recent_activity=[AuditLogRead.model_validate(row) for row in recent],
        )

    # Runtime-overridable configuration keys. Everything else (embedding model,
    # dimension, LLM, etc.) is read straight from environment-backed settings.
    _OVERRIDABLE_KEYS = ("chunk_size_chars", "chunk_overlap_chars", "retrieval_top_k")

    def config_overrides(self) -> dict[str, str]:
        """Return all persisted config overrides keyed by setting name."""
        rows = self._session.scalars(select(ConfigOverride)).all()
        return {row.key: row.value for row in rows}

    def _resolved_int(self, key: str, env_value: int) -> int:
        overrides = self.config_overrides()
        raw = overrides.get(key)
        if raw is None:
            return env_value
        try:
            return int(raw)
        except (TypeError, ValueError):
            return env_value

    def config_summary(self) -> ConfigSummary:
        chunk_size = self._resolved_int("chunk_size_chars", self._settings.chunk_size_chars)
        chunk_overlap = self._resolved_int(
            "chunk_overlap_chars", self._settings.chunk_overlap_chars
        )
        retrieval_top_k = self._resolved_int("retrieval_top_k", self._settings.retrieval_top_k)
        return ConfigSummary(
            embedding_model=self._settings.embedding_model,
            embedding_dim=self._settings.embedding_dim,
            chunk_size_chars=chunk_size,
            chunk_overlap_chars=chunk_overlap,
            retrieval_top_k=retrieval_top_k,
            retrieval_min_score=self._settings.retrieval_min_score,
            llm_provider=self._settings.llm_provider,
            llm_model=self._settings.llm_model,
        )

    def update_config_overrides(self, patch: ConfigPatch, actor_id: uuid.UUID) -> ConfigSummary:
        """Persist admin configuration overrides and return the resolved summary."""

        def resolved(key: str, env_value: int) -> int:
            return self._resolved_int(key, env_value)

        next_size = (
            patch.chunk_size_chars
            if patch.chunk_size_chars is not None
            else resolved("chunk_size_chars", self._settings.chunk_size_chars)
        )
        next_overlap = (
            patch.chunk_overlap_chars
            if patch.chunk_overlap_chars is not None
            else resolved("chunk_overlap_chars", self._settings.chunk_overlap_chars)
        )
        if next_overlap >= next_size:
            raise ValidationError("chunk_overlap_chars must be smaller than chunk_size_chars")

        updates: dict[str, str] = {}
        if patch.chunk_size_chars is not None:
            updates["chunk_size_chars"] = str(patch.chunk_size_chars)
        if patch.chunk_overlap_chars is not None:
            updates["chunk_overlap_chars"] = str(patch.chunk_overlap_chars)
        if patch.retrieval_top_k is not None:
            updates["retrieval_top_k"] = str(patch.retrieval_top_k)

        for key, value in updates.items():
            existing = self._session.get(ConfigOverride, key)
            if existing is None:
                existing = ConfigOverride(key=key, updated_by=actor_id)
                self._session.add(existing)
            existing.value = value
            existing.updated_by = actor_id

        self._audit.record(
            "CONFIG_UPDATED",
            target_type="config",
            actor_user_id=actor_id,
            metadata=updates,
        )
        self._session.commit()
        return self.config_summary()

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

    def kb_access(self, user_id: uuid.UUID) -> UserKbAccessRead:
        """List the knowledge bases explicitly granted to one user."""
        self._require_user(user_id)
        granted = self._session.scalars(
            select(UserKbAccess.kb_id)
            .where(UserKbAccess.user_id == user_id)
            .order_by(UserKbAccess.created_at.asc(), UserKbAccess.kb_id.asc())
        ).all()
        return UserKbAccessRead(user_id=user_id, kb_ids=list(granted))

    def set_kb_access(
        self, user_id: uuid.UUID, kb_ids: list[uuid.UUID], actor_id: uuid.UUID
    ) -> UserKbAccessRead:
        """Replace a user's grants; unknown knowledge bases are rejected."""
        self._require_user(user_id)
        requested = list(dict.fromkeys(kb_ids))
        existing = set(
            self._session.scalars(
                select(KnowledgeBase.id).where(KnowledgeBase.id.in_(requested))
            ).all()
        )
        if existing != set(requested):
            raise ValidationError("One or more knowledge bases do not exist.")
        self._session.execute(delete(UserKbAccess).where(UserKbAccess.user_id == user_id))
        for kb_id in requested:
            self._session.add(UserKbAccess(user_id=user_id, kb_id=kb_id, granted_by=actor_id))
        self._audit.record(
            "USER_KB_ACCESS_UPDATED",
            target_type="user",
            target_id=user_id,
            actor_user_id=actor_id,
            metadata={"kb_ids": [str(kb_id) for kb_id in requested]},
        )
        self._session.commit()
        return UserKbAccessRead(user_id=user_id, kb_ids=requested)

    def _require_user(self, user_id: uuid.UUID) -> User:
        user = self._session.get(User, user_id)
        if user is None:
            raise NotFoundError("User not found.")
        return user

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

    def _top_documents(self, limit: int = 5) -> list[QueriedDocument]:
        """Most-cited documents across stored answers, from the sources snapshots."""
        source = (
            func.jsonb_array_elements(Message.sources)
            .table_valued("value", joins_implicitly=True)
            .alias("source")
        )
        name = cast(source.c.value, JSONB)["document_name"].astext
        rows = self._session.execute(
            select(name.label("document_name"), func.count().label("citations"))
            .select_from(Message)
            .join(source, true())
            .where(Message.sources.is_not(None))
            .group_by(name)
            .order_by(func.count().desc(), name)
            .limit(limit)
        ).all()
        return [
            QueriedDocument(document_name=row.document_name, citations=row.citations)
            for row in rows
        ]


def _rounded(value: object) -> int | None:
    return None if value is None else round(float(value))
