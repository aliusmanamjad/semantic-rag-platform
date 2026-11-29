"""Config-selected embedding provider adapters; model loading stays lazy."""

from __future__ import annotations

import logging
from collections.abc import Callable, Iterable, Sequence
from typing import Protocol, cast

from tenacity import (
    Retrying,
    before_sleep_log,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential_jitter,
)

from app.core.config import Settings
from rag.domain.errors import ProcessingError, ServiceUnavailableError, ValidationError
from rag.ports import EmbeddingProvider

logger = logging.getLogger(__name__)

_PROVIDER = "sentence_transformers"


class _LocalEncoder(Protocol):
    def encode(
        self,
        texts: list[str],
        *,
        batch_size: int,
        normalize_embeddings: bool,
        convert_to_numpy: bool,
    ) -> Iterable[Iterable[float]]: ...

    def get_sentence_embedding_dimension(self) -> int: ...


class SentenceTransformerEmbeddingProvider:
    """Local sentence-transformers adapter selected by `EMBEDDING_PROVIDER`."""

    def __init__(self, settings: Settings) -> None:
        self._config = settings.embedding_config
        self._hf_home = settings.hf_home
        self._model: _LocalEncoder | None = None
        self._retryer = Retrying(
            stop=stop_after_attempt(settings.embedding_max_attempts),
            wait=wait_exponential_jitter(multiplier=0.5, max=4),
            retry=retry_if_exception_type(ServiceUnavailableError),
            before_sleep=before_sleep_log(logger, logging.WARNING),
            reraise=True,
        )

    @property
    def model_id(self) -> str:
        return self._config.model_id

    @property
    def dimension(self) -> int:
        return self._config.dimension

    def embed_passages(self, texts: Sequence[str]) -> tuple[tuple[float, ...], ...]:
        if not texts:
            return ()
        return self._encode(tuple(f"{self._config.passage_prefix}{text}" for text in texts))

    def embed_query(self, text: str) -> tuple[float, ...]:
        return self._encode((f"{self._config.query_prefix}{text}",))[0]

    def _encode(self, texts: tuple[str, ...]) -> tuple[tuple[float, ...], ...]:
        return self._retryer(self._encode_once, texts)

    def _encode_once(self, texts: tuple[str, ...]) -> tuple[tuple[float, ...], ...]:
        model = self._model_or_load()
        try:
            encoded = model.encode(
                list(texts),
                batch_size=self._config.batch_size,
                normalize_embeddings=True,
                convert_to_numpy=True,
            )
        except Exception as exc:
            raise ServiceUnavailableError("Embedding inference failed.") from exc
        return tuple(tuple(float(value) for value in vector) for vector in encoded)

    def _model_or_load(self) -> _LocalEncoder:
        if self._model is None:
            self._model = self._load_model()
        return self._model

    def _load_model(self) -> _LocalEncoder:
        try:
            from sentence_transformers import SentenceTransformer
        except Exception as exc:
            raise ServiceUnavailableError("The embedding provider is unavailable.") from exc
        factory = cast(Callable[..., _LocalEncoder], SentenceTransformer)
        try:
            model = factory(
                self._config.model_id,
                device=self._config.device,
                cache_folder=str(self._hf_home),
            )
        except Exception as exc:
            raise ServiceUnavailableError("The configured embedding model could not load.") from exc
        if model.get_sentence_embedding_dimension() != self._config.dimension:
            raise ProcessingError("The embedding model dimension does not match configuration.")
        return model


def create_embedding_provider(settings: Settings) -> EmbeddingProvider:
    """Build the configured provider without loading heavy model weights."""
    if settings.embedding_provider == _PROVIDER:
        return SentenceTransformerEmbeddingProvider(settings)
    raise ValidationError("The configured embedding provider is not supported.")


__all__ = ["SentenceTransformerEmbeddingProvider", "create_embedding_provider"]
