"""Port for swappable embedding providers."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol


class EmbeddingProvider(Protocol):
    """Turn text into fixed-dimension vectors for one configured model."""

    @property
    def model_id(self) -> str:
        """Stable model identifier persisted with every vector."""
        ...

    @property
    def dimension(self) -> int:
        """Dimension asserted against configuration before any write."""
        ...

    def embed_passages(self, texts: Sequence[str]) -> tuple[tuple[float, ...], ...]:
        """Embed document passages in deterministic input order."""
        ...

    def embed_query(self, text: str) -> tuple[float, ...]:
        """Embed one query with the provider's query-side convention."""
        ...
