"""Admin-managed LLM registry plus per-request model resolution for chat.

The registry stores OpenAI-compatible endpoints. An assignment binds one
endpoint to a role, optionally narrowed to a knowledge base. Chat resolution
prefers the most specific match: (role, KB) of the evidence, then the role
default; anything else falls back to the environment-configured LLM.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from typing import cast

import httpx
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.db.models.catalog import Document, KnowledgeBase
from app.db.models.llm import LlmAssignment, LlmModel
from app.schemas.llm import (
    LlmAssignmentRead,
    LlmAssignmentWrite,
    LlmKind,
    LlmModelPatch,
    LlmModelRead,
    LlmModelWrite,
    LlmRole,
)
from app.services.access import AccessContext
from app.services.llm_provider import LlmConnection, OpenAiCompatibleLlmProvider
from rag.domain.errors import NotFoundError, ValidationError
from rag.domain.llm import LlmConfig
from rag.domain.retrieval import RetrievedChunk
from rag.ports import LlmProvider

LOCAL_DEFAULT_BASE_URL = "http://localhost:11434/v1"


class LlmRegistryService:
    """CRUD for endpoints and role/KB assignments (admin surface)."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def models(self) -> list[LlmModelRead]:
        rows = self._session.scalars(select(LlmModel).order_by(func.lower(LlmModel.label))).all()
        return [_read(row) for row in rows]

    def create_model(self, payload: LlmModelWrite, actor_id: uuid.UUID) -> LlmModelRead:
        self._require_unique_label(payload.label, None)
        row = LlmModel(
            label=payload.label.strip(),
            kind=payload.kind,
            base_url=_base_url(payload.kind, payload.base_url),
            model=payload.model.strip(),
            api_key=payload.api_key or None,
            created_by=actor_id,
        )
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return _read(row)

    def update_model(
        self, model_id: uuid.UUID, patch: LlmModelPatch, actor_id: uuid.UUID
    ) -> LlmModelRead:
        _ = actor_id
        row = self._require_model(model_id)
        if patch.label is not None:
            self._require_unique_label(patch.label, model_id)
            row.label = patch.label.strip()
        if patch.kind is not None:
            row.kind = patch.kind
        if patch.model is not None:
            row.model = patch.model.strip()
        if patch.base_url is not None or patch.kind is not None:
            candidate = patch.base_url if patch.base_url is not None else row.base_url
            row.base_url = _base_url(cast(LlmKind, row.kind), candidate)
        if patch.api_key is not None:
            row.api_key = patch.api_key or None
        self._session.commit()
        self._session.refresh(row)
        return _read(row)

    def delete_model(self, model_id: uuid.UUID, actor_id: uuid.UUID) -> None:
        _ = actor_id
        self._session.delete(self._require_model(model_id))
        self._session.commit()

    def assignments(self) -> list[LlmAssignmentRead]:
        rows = self._session.scalars(
            select(LlmAssignment).order_by(
                LlmAssignment.role,
                LlmAssignment.kb_id,
                LlmAssignment.is_active.desc(),
                LlmAssignment.updated_at.desc(),
                LlmAssignment.id.desc(),
            )
        ).all()
        return [_assignment(row) for row in rows]

    def assign(self, payload: LlmAssignmentWrite, actor_id: uuid.UUID) -> LlmAssignmentRead:
        if self._session.get(LlmModel, payload.llm_model_id) is None:
            raise ValidationError("The language model does not exist.")
        if payload.kb_id is not None and self._session.get(KnowledgeBase, payload.kb_id) is None:
            raise ValidationError("The knowledge base does not exist.")
        statement = select(LlmAssignment).where(
            LlmAssignment.llm_model_id == payload.llm_model_id,
            LlmAssignment.role == payload.role,
        )
        statement = (
            statement.where(LlmAssignment.kb_id == payload.kb_id)
            if payload.kb_id is not None
            else statement.where(LlmAssignment.kb_id.is_(None))
        )
        row = self._session.scalar(statement)
        if row is None:
            row = LlmAssignment(
                role=payload.role,
                kb_id=payload.kb_id,
                llm_model_id=payload.llm_model_id,
                is_active=False,
            )
            self._session.add(row)
            self._session.flush()
        row.updated_by = actor_id
        self._activate(row)
        self._session.commit()
        self._session.refresh(row)
        return _assignment(row)

    def set_active(
        self, assignment_id: uuid.UUID, is_active: bool, actor_id: uuid.UUID
    ) -> LlmAssignmentRead:
        """Toggle an assignment; activating one shadows the rest of its group."""
        row = self._session.get(LlmAssignment, assignment_id)
        if row is None:
            raise NotFoundError("Assignment not found.")
        row.updated_by = actor_id
        if is_active:
            self._activate(row)
        else:
            row.is_active = False
        self._session.commit()
        self._session.refresh(row)
        return _assignment(row)

    def _activate(self, row: LlmAssignment) -> None:
        """Make `row` the only active assignment of its (role, KB) group."""
        siblings = select(LlmAssignment).where(
            LlmAssignment.role == row.role,
            LlmAssignment.id != row.id,
            LlmAssignment.is_active.is_(True),
            LlmAssignment.kb_id.is_(None)
            if row.kb_id is None
            else LlmAssignment.kb_id == row.kb_id,
        )
        for sibling in self._session.scalars(siblings).all():
            sibling.is_active = False
        self._session.flush()
        row.is_active = True

    def unassign(self, assignment_id: uuid.UUID, actor_id: uuid.UUID) -> None:
        _ = actor_id
        row = self._session.get(LlmAssignment, assignment_id)
        if row is None:
            raise NotFoundError("Assignment not found.")
        self._session.delete(row)
        self._session.commit()

    def _require_model(self, model_id: uuid.UUID) -> LlmModel:
        row = self._session.get(LlmModel, model_id)
        if row is None:
            raise NotFoundError("Language model not found.")
        return row

    def _require_unique_label(self, label: str, model_id: uuid.UUID | None) -> None:
        row = self._session.scalar(
            select(LlmModel.id).where(func.lower(LlmModel.label) == label.strip().lower())
        )
        if row is not None and row != model_id:
            raise ValidationError("A language model with that label already exists.")


class LlmResolver:
    """Pick the assigned model for a chat principal without touching RAG internals."""

    def __init__(
        self,
        settings: Settings,
        factory: sessionmaker[Session],
        client: httpx.Client,
    ) -> None:
        self._settings = settings
        self._factory = factory
        self._client = client

    def select(
        self, context: AccessContext, chunks: Sequence[RetrievedChunk]
    ) -> tuple[LlmProvider, LlmConfig] | None:
        role = role_for(context)
        if role is None:
            return None
        with self._factory() as session:
            document_ids = [chunk.document_id for chunk in chunks]
            kb_ids = set(
                session.scalars(select(Document.kb_id).where(Document.id.in_(document_ids))).all()
            )
            model = resolve_model(session, role, kb_ids)
            if model is None:
                return None
            connection = LlmConnection(
                base_url=model.base_url,
                model_id=model.model,
                api_key=model.api_key or "",
                timeout_sec=self._settings.llm_timeout_sec,
                max_attempts=self._settings.llm_max_attempts,
                reasoning_effort=self._settings.llm_reasoning_effort,
            )
            provider = OpenAiCompatibleLlmProvider(connection, self._client)
        config = LlmConfig(
            model_id=model.model,
            temperature=self._settings.llm_temperature,
            max_tokens=self._settings.llm_max_tokens,
        )
        return provider, config


def role_for(context: AccessContext) -> str | None:
    """Map a principal to the assignment role it resolves under."""
    if context.public_session is not None:
        return "public"
    if context.api_client is not None:
        return "api"
    if context.user is not None:
        return context.user.role.value
    return None


def resolve_model(session: Session, role: str, kb_ids: set[uuid.UUID]) -> LlmModel | None:
    """Return the active model for `role`, preferring an exact KB match.

    Only active assignments compete; the newest one is a defensive tiebreak in
    case legacy rows predate the active-assignment uniqueness.
    """
    rows = session.scalars(
        select(LlmAssignment).where(
            LlmAssignment.role == role,
            LlmAssignment.is_active.is_(True),
            or_(LlmAssignment.kb_id.is_(None), LlmAssignment.kb_id.in_(kb_ids)),
        )
    ).all()
    newest_first = sorted(rows, key=lambda row: (row.updated_at, str(row.id)), reverse=True)
    exact = [row for row in newest_first if row.kb_id is not None]
    chosen = exact[0] if exact else next((row for row in newest_first if row.kb_id is None), None)
    return session.get(LlmModel, chosen.llm_model_id) if chosen is not None else None


def _read(row: LlmModel) -> LlmModelRead:
    return LlmModelRead(
        id=row.id,
        label=row.label,
        kind=cast(LlmKind, row.kind),
        base_url=row.base_url,
        model=row.model,
        has_api_key=bool(row.api_key),
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _assignment(row: LlmAssignment) -> LlmAssignmentRead:
    return LlmAssignmentRead(
        id=row.id,
        llm_model_id=row.llm_model_id,
        role=cast(LlmRole, row.role),
        kb_id=row.kb_id,
        is_active=row.is_active,
    )


def _base_url(kind: LlmKind, base_url: str | None) -> str:
    if kind == "local":
        return (base_url or LOCAL_DEFAULT_BASE_URL).rstrip("/")
    if not base_url or not base_url.strip():
        raise ValidationError("A cloud language model needs a base URL.")
    return base_url.strip().rstrip("/")


__all__ = [
    "LOCAL_DEFAULT_BASE_URL",
    "LlmRegistryService",
    "LlmResolver",
    "resolve_model",
    "role_for",
]
