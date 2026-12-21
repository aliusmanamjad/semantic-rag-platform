"""Application retrieval service: authorize in SQL, embed, fuse, rerank."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.services.access import AccessContext, visible_kb_ids
from app.services.vector_store import PgVectorStore
from rag.domain.errors import ValidationError
from rag.domain.retrieval import RetrievalRequest, RetrievedChunk
from rag.ports import EmbeddingProvider, Reranker, VectorStore
from rag.services import fuse_retrieval_channels, rank_retrieval_candidates


class RetrievalService:
    """Return grounded candidates from KBs the principal may read."""

    def __init__(
        self,
        settings: Settings,
        factory: sessionmaker[Session],
        provider: EmbeddingProvider,
        store: VectorStore | None = None,
        reranker: Reranker | None = None,
    ) -> None:
        self._settings = settings
        self._factory = factory
        self._provider = provider
        self._store = store or PgVectorStore(factory, settings)
        self._reranker = reranker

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
        config = self._settings.retrieval_config
        vector = self._provider.embed_query(question)
        dense = rank_retrieval_candidates(
            candidates=self._store.search(vector, request, config), config=config
        )
        if self._settings.keyword_search_enabled:
            keyword = self._store.search_keyword(question, request, config)
            fused = fuse_retrieval_channels(dense=dense, keyword=keyword, limit=config.top_k)
        else:
            fused = dense
        if self._reranker is None:
            return fused
        return self._reranker.rerank(question, fused, self._settings.rerank_top_n)


__all__ = ["RetrievalService"]
