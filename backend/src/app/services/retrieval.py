"""Application retrieval service: authorize in SQL, embed, then rank."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.services.access import AccessContext, visible_kb_ids
from app.services.vector_store import PgVectorStore
from rag.domain.errors import ValidationError
from rag.domain.retrieval import RetrievalRequest, RetrievedChunk
from rag.ports import EmbeddingProvider, VectorStore
from rag.services import rank_retrieval_candidates


class RetrievalService:
    """Return grounded candidates from KBs the principal may read."""

    def __init__(
        self,
        settings: Settings,
        factory: sessionmaker[Session],
        provider: EmbeddingProvider,
        store: VectorStore | None = None,
    ) -> None:
        self._settings = settings
        self._factory = factory
        self._provider = provider
        self._store = store or PgVectorStore(factory, settings)

    def retrieve(
        self,
        question: str,
        context: AccessContext,
        *,
        kb_id: uuid.UUID | None = None,
        document_id: uuid.UUID | None = None,
    ) -> Sequence[RetrievedChunk]:
        """Embed the question and return only active, indexed, authorized chunks."""
        if not question.strip():
            raise ValidationError("A question is required.")
        with self._factory() as session:
            allowed = tuple(visible_kb_ids(session, context))
        if not allowed:
            return ()
        request = RetrievalRequest(
            question=question,
            allowed_kb_ids=allowed,
            kb_id=kb_id,
            document_id=document_id,
        )
        vector = self._provider.embed_query(question)
        candidates = self._store.search(vector, request, self._settings.retrieval_config)
        return rank_retrieval_candidates(
            candidates=candidates, config=self._settings.retrieval_config
        )


__all__ = ["RetrievalService"]
