"""Unit tests for framework-free duplicate detection (B4)."""

from __future__ import annotations

import uuid

from rag.dedupe import content_fingerprint, jaccard_estimate, minhash_signature
from rag.domain.dedupe import ComparableVersion, DuplicateConfig
from rag.domain.enums import DuplicateLevel
from rag.services import detect_duplicates
from tests.fixtures.generate import DEDUPE_NEAR_TEXT, DEDUPE_TEXT, DEDUPE_TOPIC_TEXT

CONFIG = DuplicateConfig(jaccard_threshold=0.85, shingle_words=5, minhash_perms=128)


def _version(
    text: str, *, sha256: str = "", version_id: uuid.UUID | None = None
) -> ComparableVersion:
    return ComparableVersion(
        version_id=version_id or uuid.uuid4(),
        sha256=sha256,
        text_sha256=content_fingerprint(text),
        minhash=minhash_signature(text, CONFIG),
    )


def test_fingerprint_is_case_and_whitespace_invariant() -> None:
    assert content_fingerprint("Hello   World\nAgain") == content_fingerprint("hello world again")
    assert content_fingerprint(" \n\t ") is None


def test_minhash_is_deterministic_and_jaccard_is_bounded() -> None:
    first = minhash_signature(DEDUPE_TEXT, CONFIG)
    assert first == minhash_signature(DEDUPE_TEXT, CONFIG)
    assert len(first) == CONFIG.minhash_perms
    assert jaccard_estimate(first, first) == 1.0
    assert jaccard_estimate(first, ()) == 0.0
    assert jaccard_estimate(first, minhash_signature(DEDUPE_TOPIC_TEXT, CONFIG)) < 0.5


def test_detect_reports_l1_l2_and_l3_but_not_same_topic() -> None:
    source_id = uuid.uuid4()
    source = ComparableVersion(source_id, "exact-sha", None, None)
    exact = ComparableVersion(uuid.uuid4(), "exact-sha", None, None)
    renamed = ComparableVersion(uuid.uuid4(), "renamed-sha", content_fingerprint(DEDUPE_TEXT), None)
    near = _version(DEDUPE_NEAR_TEXT, sha256="near-sha")
    topic = _version(DEDUPE_TOPIC_TEXT, sha256="topic-sha")

    result = detect_duplicates(
        source=source,
        canonical_text=DEDUPE_TEXT,
        candidates=(exact, renamed, near, topic),
        config=CONFIG,
    )

    by_id = {match.matched_version_id: match for match in result.matches}
    assert by_id[exact.version_id].level is DuplicateLevel.L1_EXACT
    assert by_id[exact.version_id].score == 1.0
    assert by_id[renamed.version_id].level is DuplicateLevel.L2_CONTENT
    assert by_id[near.version_id].level is DuplicateLevel.L3_NEAR
    assert by_id[near.version_id].score >= CONFIG.jaccard_threshold
    assert topic.version_id not in by_id
    assert result.text_sha256 == content_fingerprint(DEDUPE_TEXT)
    assert result.minhash is not None


def test_strongest_level_wins_and_self_is_ignored() -> None:
    source_id = uuid.uuid4()
    candidate_id = uuid.uuid4()
    candidate = _version(DEDUPE_TEXT, sha256="shared", version_id=candidate_id)
    result = detect_duplicates(
        source=ComparableVersion(source_id, "shared", None, None),
        canonical_text=DEDUPE_TEXT,
        candidates=(candidate, ComparableVersion(source_id, "shared", None, None)),
        config=CONFIG,
    )
    assert len(result.matches) == 1
    assert result.matches[0].level is DuplicateLevel.L1_EXACT
    assert result.matches[0].matched_version_id == candidate_id


def test_empty_text_creates_no_content_candidates() -> None:
    result = detect_duplicates(
        source=ComparableVersion(uuid.uuid4(), "source", None, None),
        canonical_text=" \n ",
        candidates=(_version(DEDUPE_TEXT, sha256="other"),),
        config=CONFIG,
    )
    assert result.text_sha256 is None
    assert result.minhash is None
    assert result.matches == ()


def test_threshold_is_configurable() -> None:
    strict = DuplicateConfig(jaccard_threshold=1.0, shingle_words=5, minhash_perms=128)
    result = detect_duplicates(
        source=ComparableVersion(uuid.uuid4(), "source", None, None),
        canonical_text=DEDUPE_TEXT,
        candidates=(_version(DEDUPE_NEAR_TEXT, sha256="near"),),
        config=strict,
    )
    assert result.matches == ()
