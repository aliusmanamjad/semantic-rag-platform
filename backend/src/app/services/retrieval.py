"""Application retrieval service: authorize in SQL, embed, fuse, rerank."""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import replace

from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.services.access import AccessContext, visible_kb_ids
from app.services.vector_store import PgVectorStore
from rag.domain.errors import ValidationError
from rag.domain.retrieval import RetrievalConfig, RetrievalRequest, RetrievedChunk
from rag.ports import EmbeddingProvider, Reranker, VectorStore
from rag.services import (
    collapse_duplicate_chunks,
    expand_query_text,
    fuse_retrieval_channels,
    fuse_retrieval_lists,
    rank_retrieval_candidates,
    split_query_variants,
    trim_question_for_embedding,
)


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
        expanded = expand_query_text(
            question=question, groups=self._settings.query_synonym_groups
        )
        variants = split_query_variants(
            question=expanded, max_subqueries=self._settings.retrieval_fanout_max
        )
        # With a reranker in the chain the dense similarity floor moves to the
        # reranker's own score: thresholding before fusion silently discards
        # candidates that the cross-encoder would have ranked first.
        recall = (
            _recall_config(config, self._settings.retrieval_recall_k)
            if self._reranker is not None
            else config
        )
        lists: list[Sequence[RetrievedChunk]] = []
        for variant in variants:
            embed_text = variant
            if self._settings.adaptive_retrieval_enabled:
                embed_text = trim_question_for_embedding(question=variant)
            vector = self._provider.embed_query(embed_text)
            dense = rank_retrieval_candidates(
                candidates=self._store.search(vector, request, recall), config=recall
            )
            if self._settings.keyword_search_enabled:
                keyword = self._store.search_keyword(variant, request, recall)
                lists.append(
                    fuse_retrieval_channels(dense=dense, keyword=keyword, limit=recall.top_k)
                )
            else:
                lists.append(dense)
        fused = fuse_retrieval_lists(lists=lists, limit=recall.top_k)
        collapsed = collapse_duplicate_chunks(
            items=fused,
            threshold=self._settings.near_dup_jaccard_threshold,
            shingle_words=self._settings.near_dup_shingle_words,
        )
        if self._reranker is None:
            return collapsed[: config.top_k]
        return self._reranker.rerank(question, collapsed, self._settings.rerank_top_n)


def _recall_config(config: RetrievalConfig, recall_k: int) -> RetrievalConfig:
    """Widen recall for a later reranking stage: no cosine floor, deeper list."""
    return replace(config, min_score=0.0, top_k=max(config.top_k, recall_k))


__all__ = ["RetrievalService"]
