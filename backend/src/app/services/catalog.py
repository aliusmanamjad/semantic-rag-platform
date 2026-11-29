from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models.catalog import Document, KnowledgeBase
from app.schemas.catalog import KnowledgeBaseRead, KnowledgeBaseWrite
from app.services.access import AccessContext, visible_kb_ids
from app.services.audit import AuditService
from rag.domain.errors import NotFoundError, ValidationError


class KnowledgeBaseService:
    """Knowledge-base CRUD with SQL-level access filtering."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._audit = AuditService(session)

    def list(self, context: AccessContext) -> list[KnowledgeBaseRead]:
        rows = self._session.execute(
            select(KnowledgeBase, func.count(Document.id))
            .outerjoin(Document)
            .where(KnowledgeBase.id.in_(visible_kb_ids(self._session, context)))
            .group_by(KnowledgeBase.id)
            .order_by(KnowledgeBase.name)
        ).all()
        return [self._to_read(kb, count) for kb, count in rows]

    def get(self, context: AccessContext, kb_id: uuid.UUID) -> KnowledgeBaseRead:
        row = self._session.execute(
            select(KnowledgeBase, func.count(Document.id))
            .outerjoin(Document)
            .where(
                KnowledgeBase.id == kb_id,
                KnowledgeBase.id.in_(visible_kb_ids(self._session, context)),
            )
            .group_by(KnowledgeBase.id)
        ).one_or_none()
        if row is None:
            raise NotFoundError("Knowledge base not found.")
        return self._to_read(*row)

    def create(self, payload: KnowledgeBaseWrite, actor_id: uuid.UUID) -> KnowledgeBaseRead:
        kb = KnowledgeBase(
            name=payload.name.strip(),
            description=payload.description,
            access_level=payload.access_level,
        )
        self._session.add(kb)
        self._audit.record(
            "KB_CREATED", target_type="knowledge_base", target_id=kb.id, actor_user_id=actor_id
        )
        self._commit_unique_name()
        return KnowledgeBaseRead.model_validate(kb).model_copy(update={"document_count": 0})

    def update(
        self, kb_id: uuid.UUID, payload: KnowledgeBaseWrite, actor_id: uuid.UUID
    ) -> KnowledgeBaseRead:
        kb = self._session.get(KnowledgeBase, kb_id)
        if kb is None:
            raise NotFoundError("Knowledge base not found.")
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(kb, field, value.strip() if field == "name" else value)
        self._audit.record(
            "KB_UPDATED", target_type="knowledge_base", target_id=kb.id, actor_user_id=actor_id
        )
        self._commit_unique_name()
        count = (
            self._session.scalar(
                select(func.count()).select_from(Document).where(Document.kb_id == kb.id)
            )
            or 0
        )
        return KnowledgeBaseRead.model_validate(kb).model_copy(update={"document_count": count})

    def delete(self, kb_id: uuid.UUID, actor_id: uuid.UUID) -> None:
        kb = self._session.get(KnowledgeBase, kb_id)
        if kb is None:
            raise NotFoundError("Knowledge base not found.")
        self._audit.record(
            "KB_DELETED", target_type="knowledge_base", target_id=kb.id, actor_user_id=actor_id
        )
        self._session.delete(kb)
        self._session.commit()

    def _commit_unique_name(self) -> None:
        try:
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            raise ValidationError("A knowledge base with that name already exists.") from exc

    @staticmethod
    def _to_read(kb: KnowledgeBase, count: int) -> KnowledgeBaseRead:
        return KnowledgeBaseRead.model_validate(kb).model_copy(update={"document_count": count})
