"""Public framework-free facade for ranking SQL-filtered retrieval hits."""

from __future__ import annotations

from collections.abc import Sequence

from rag.domain.retrieval import RetrievalCandidate, RetrievalConfig, RetrievedChunk
from rag.retrieval import rank_candidates as _rank_candidates
from rag.retrieval.query import adapt_config as _adapt_config
from rag.retrieval.query import expand_query as _expand_query
from rag.retrieval.query import split_subqueries as _split_subqueries
from rag.retrieval.query import trim_for_embedding as _trim_for_embedding
from rag.retrieval.service import collapse_near_duplicates as _collapse_near_duplicates
from rag.retrieval.service import fuse_candidates as _fuse_candidates
from rag.retrieval.service import fuse_many as _fuse_many


def adapt_retrieval_config(*, question: str, config: RetrievalConfig) -> RetrievalConfig:
    """Reshape retrieval parameters to the question's length and specificity."""
    return _adapt_config(question, config)


def trim_question_for_embedding(*, question: str) -> str:
    """Keep head and tail of an over-long question before embedding."""
    return _trim_for_embedding(question)


def expand_query_text(*, question: str, groups: Sequence[Sequence[str]]) -> str:
    """Append configured spelling variants and synonyms triggered by the question."""
    return _expand_query(question, groups)


def split_query_variants(*, question: str, max_subqueries: int) -> tuple[str, ...]:
    """Return the question plus its 'or' alternatives and a stopword-free variant."""
    return _split_subqueries(question, max_subqueries=max_subqueries)


def fuse_retrieval_lists(
    *, lists: Sequence[Sequence[RetrievedChunk]], limit: int
) -> tuple[RetrievedChunk, ...]:
    """Merge any number of ranked retrieval lists with reciprocal rank fusion."""
    return _fuse_many(lists=lists, limit=limit)


def collapse_duplicate_chunks(
    *,
    items: Sequence[RetrievedChunk],
    threshold: float,
    shingle_words: int,
) -> tuple[RetrievedChunk, ...]:
    """Keep only the best-ranked copy of near-identical chunks."""
    return _collapse_near_duplicates(
        items=items, threshold=threshold, shingle_words=shingle_words
    )


def rank_retrieval_candidates(
    *, candidates: Sequence[RetrievalCandidate], config: RetrievalConfig
) -> tuple[RetrievedChunk, ...]:
    """Apply threshold and top_k to candidates supplied by the app adapter."""
    return _rank_candidates(candidates=candidates, config=config)


def fuse_retrieval_channels(
    *,
    dense: Sequence[RetrievedChunk],
    keyword: Sequence[RetrievalCandidate],
    limit: int,
) -> tuple[RetrievedChunk, ...]:
    """Merge the dense and keyword rankings with reciprocal rank fusion."""
    return _fuse_candidates(dense=dense, keyword=keyword, limit=limit)


__all__ = [
    "adapt_retrieval_config",
    "collapse_duplicate_chunks",
    "expand_query_text",
    "fuse_retrieval_channels",
    "fuse_retrieval_lists",
    "rank_retrieval_candidates",
    "split_query_variants",
    "trim_question_for_embedding",
]
