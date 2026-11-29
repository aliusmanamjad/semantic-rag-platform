"""Port for a swappable streaming LLM provider."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from typing import Protocol

from rag.domain.llm import LlmConfig, LlmMessage


class LlmProvider(Protocol):
    """Stream tokens from a configured model without framework dependencies."""

    @property
    def model_id(self) -> str:
        """Return the configured model identifier."""
        ...

    def stream(self, messages: Sequence[LlmMessage], config: LlmConfig) -> Iterator[str]:
        """Return a token iterator; transient retries happen before any token is emitted."""
        ...


__all__ = ["LlmProvider"]
