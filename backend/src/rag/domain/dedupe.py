"""Framework-free value objects for duplicate detection."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from rag.domain.enums import DuplicateLevel


@dataclass(frozen=True, slots=True)
class DuplicateConfig:
    """Thresholds supplied by configuration, never hard-coded in detectors."""

    jaccard_threshold: float
    shingle_words: int
    minhash_perms: int


@dataclass(frozen=True, slots=True)
class ComparableVersion:
    """The minimum version data needed to compare against another version."""

    version_id: UUID
    sha256: str
    text_sha256: str | None
    minhash: tuple[int, ...] | None


@dataclass(frozen=True, slots=True)
class DuplicateMatch:
    """One detected match; a matched version is reported at its strongest level."""

    matched_version_id: UUID
    level: DuplicateLevel
    score: float


@dataclass(frozen=True, slots=True)
class DetectionResult:
    """Fingerprints to persist plus the candidate matches for a source version."""

    text_sha256: str | None
    minhash: tuple[int, ...] | None
    matches: tuple[DuplicateMatch, ...]
