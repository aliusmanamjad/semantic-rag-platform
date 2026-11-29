"""Public framework-free facade for duplicate detection."""

from __future__ import annotations

from collections.abc import Sequence

from rag.dedupe import analyze_duplicates
from rag.domain.dedupe import ComparableVersion, DetectionResult, DuplicateConfig


def detect_duplicates(
    *,
    source: ComparableVersion,
    canonical_text: str,
    candidates: Sequence[ComparableVersion],
    config: DuplicateConfig,
) -> DetectionResult:
    """Compare one normalized version with the candidates supplied by `app`."""
    return analyze_duplicates(
        source=source, canonical_text=canonical_text, candidates=candidates, config=config
    )


__all__ = ["detect_duplicates"]
