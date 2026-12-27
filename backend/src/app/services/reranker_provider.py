"""Config-selected cross-encoder reranker; model loading stays lazy."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Protocol, cast

from rag.domain.errors import ServiceUnavailableError
from rag.domain.retrieval import RetrievedChunk

logger = logging.getLogger(__name__)


class _CrossEncoder(Protocol):
    def predict(self, sentences: Sequence[tuple[str, str]]) -> Sequence[float]: ...


class CrossEncoderReranker:
    """Re-score (question, chunk) pairs with a local cross-encoder."""

    def __init__(self, model_id: str, device: str = "cpu", min_score: float = 0.0) -> None:
        self._model_id = model_id
        self._device = device
        self._min_score = min_score
        self._model: _CrossEncoder | None = None

    def rerank(
        self, question: str, chunks: Sequence[RetrievedChunk], top_n: int
    ) -> tuple[RetrievedChunk, ...]:
        if not chunks or top_n <= 0:
            return ()
        scores = self._model_or_load().predict([(question, chunk.text) for chunk in chunks])
        return select_reranked(chunks, scores, top_n=top_n, min_score=self._min_score)

    def _model_or_load(self) -> _CrossEncoder:
        if self._model is None:
            self._model = self._load()
        return self._model

    def _load(self) -> _CrossEncoder:
        try:
            from sentence_transformers import CrossEncoder
        except Exception as exc:
            raise ServiceUnavailableError("The reranker is unavailable.") from exc
        try:
            return cast(_CrossEncoder, CrossEncoder(self._model_id, device=self._device))
        except Exception as exc:
            raise ServiceUnavailableError("The reranker model could not load.") from exc


def select_reranked(
    chunks: Sequence[RetrievedChunk],
    scores: Sequence[float],
    *,
    top_n: int,
    min_score: float,
) -> tuple[RetrievedChunk, ...]:
    """Keep chunks whose relevance score clears the floor, best first."""
    ranked = sorted(
        zip(chunks, scores, strict=False),
        key=lambda pair: (-float(pair[1]), str(pair[0].chunk_id)),
    )
    return tuple(chunk for chunk, score in ranked if float(score) >= min_score)[:top_n]


__all__ = ["CrossEncoderReranker", "select_reranked"]
