"""Unit tests for the config-selected embedding provider adapter (B6)."""

from __future__ import annotations

from collections.abc import Iterable

import pytest
from tenacity import Retrying, retry_if_exception_type, stop_after_attempt, wait_none

from app.core.config import Settings
from app.services.embedding_provider import SentenceTransformerEmbeddingProvider
from rag.domain.errors import ServiceUnavailableError

pytestmark = pytest.mark.unit


class _Encoder:
    def __init__(self, *, fail_times: int = 0) -> None:
        self.fail_times = fail_times
        self.calls: list[list[str]] = []

    def encode(
        self,
        texts: list[str],
        *,
        batch_size: int,
        normalize_embeddings: bool,
        convert_to_numpy: bool,
    ) -> Iterable[Iterable[float]]:
        self.calls.append(list(texts))
        if self.fail_times:
            self.fail_times -= 1
            raise ServiceUnavailableError("Injected inference failure.")
        return [(1.0, 0.0, 0.0, 0.0) for _ in texts]

    def get_sentence_embedding_dimension(self) -> int:
        return 4


def _settings(test_settings: Settings) -> Settings:
    return test_settings.model_copy(
        update={
            "embedding_model": "test-model",
            "embedding_dim": 4,
            "embedding_batch_size": 2,
            "embedding_max_attempts": 2,
        }
    )


def test_provider_applies_query_and_passage_prefixes(test_settings: Settings) -> None:
    provider = SentenceTransformerEmbeddingProvider(_settings(test_settings))
    encoder = _Encoder()
    provider._model = encoder

    passage = provider.embed_passages(("alpha",))
    query = provider.embed_query("beta")

    assert passage == ((1.0, 0.0, 0.0, 0.0),)
    assert query == (1.0, 0.0, 0.0, 0.0)
    assert encoder.calls == [["passage: alpha"], ["query: beta"]]


def test_transient_inference_failure_is_retried(test_settings: Settings) -> None:
    provider = SentenceTransformerEmbeddingProvider(_settings(test_settings))
    encoder = _Encoder(fail_times=1)
    provider._model = encoder
    provider._retryer = Retrying(
        stop=stop_after_attempt(2),
        wait=wait_none(),
        retry=retry_if_exception_type(ServiceUnavailableError),
        reraise=True,
    )

    assert provider.embed_query("alpha") == (1.0, 0.0, 0.0, 0.0)
    assert encoder.calls == [["query: alpha"], ["query: alpha"]]
