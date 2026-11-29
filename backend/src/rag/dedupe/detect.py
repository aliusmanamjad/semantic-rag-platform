"""Pure duplicate comparison against versions in the same knowledge base."""

from __future__ import annotations

from collections.abc import Sequence
from uuid import UUID

from rag.dedupe.fingerprint import content_fingerprint, jaccard_estimate, minhash_signature
from rag.domain.dedupe import ComparableVersion, DetectionResult, DuplicateConfig, DuplicateMatch
from rag.domain.enums import DuplicateLevel

_LEVEL_RANK: dict[DuplicateLevel, int] = {
    DuplicateLevel.L1_EXACT: 0,
    DuplicateLevel.L2_CONTENT: 1,
    DuplicateLevel.L3_NEAR: 2,
}


def analyze_duplicates(
    *,
    source: ComparableVersion,
    canonical_text: str,
    candidates: Sequence[ComparableVersion],
    config: DuplicateConfig,
) -> DetectionResult:
    """Return fingerprints and the strongest match per other version."""
    fingerprint = content_fingerprint(canonical_text)
    signature = minhash_signature(canonical_text, config) if fingerprint is not None else None
    matches: dict[UUID, DuplicateMatch] = {}
    for candidate in candidates:
        if candidate.version_id == source.version_id:
            continue
        match = _best_match(source, candidate, fingerprint, signature, config)
        if match is None:
            continue
        current = matches.get(match.matched_version_id)
        if current is None or _LEVEL_RANK[match.level] < _LEVEL_RANK[current.level]:
            matches[match.matched_version_id] = match
    return DetectionResult(
        text_sha256=fingerprint,
        minhash=signature,
        matches=tuple(sorted(matches.values(), key=lambda item: str(item.matched_version_id))),
    )


def _best_match(
    source: ComparableVersion,
    candidate: ComparableVersion,
    fingerprint: str | None,
    signature: tuple[int, ...] | None,
    config: DuplicateConfig,
) -> DuplicateMatch | None:
    if source.sha256 and source.sha256 == candidate.sha256:
        return DuplicateMatch(candidate.version_id, DuplicateLevel.L1_EXACT, 1.0)
    if fingerprint is not None and fingerprint == candidate.text_sha256:
        return DuplicateMatch(candidate.version_id, DuplicateLevel.L2_CONTENT, 1.0)
    if signature is not None and candidate.minhash:
        score = jaccard_estimate(signature, candidate.minhash)
        if score >= config.jaccard_threshold:
            return DuplicateMatch(candidate.version_id, DuplicateLevel.L3_NEAR, score)
    return None


__all__ = ["analyze_duplicates"]
