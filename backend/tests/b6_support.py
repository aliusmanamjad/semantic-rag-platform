"""Deterministic fake embedding provider shared by B6 tests."""

from __future__ import annotations

from collections.abc import Sequence

from rag.domain.errors import ServiceUnavailableError


class FakeEmbeddingProvider:
    """Map a few tokens to orthogonal unit vectors without loading a model."""

    def __init__(self, model_id: str, dimension: int, *, fail_times: int = 0) -> None:
        self._model_id = model_id
        self._dimension = dimension
        self._fail_times = fail_times
        self.passage_calls: list[tuple[str, ...]] = []
        self.query_calls: list[str] = []

    @property
    def model_id(self) -> str:
        return self._model_id

    @property
    def dimension(self) -> int:
        return self._dimension

    def embed_passages(self, texts: Sequence[str]) -> tuple[tuple[float, ...], ...]:
        self.passage_calls.append(tuple(texts))
        self._maybe_fail()
        return tuple(self._vector(text) for text in texts)

    def embed_query(self, text: str) -> tuple[float, ...]:
        self.query_calls.append(text)
        self._maybe_fail()
        return self._vector(text)

    def _maybe_fail(self) -> None:
        if self._fail_times:
            self._fail_times -= 1
            raise ServiceUnavailableError("Injected embedding failure.")

    def _vector(self, text: str) -> tuple[float, ...]:
        lowered = text.lower()
        if "alpha" in lowered or "immutably" in lowered:
            index = 0
        elif "beta" in lowered or "extraction" in lowered:
            index = 1
        elif "gamma" in lowered or "normalization" in lowered:
            index = 2
        else:
            index = 3
        vector = [0.0] * self._dimension
        vector[index] = 1.0
        return tuple(vector)


__all__ = ["FakeEmbeddingProvider"]
