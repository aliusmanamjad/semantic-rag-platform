"""Deterministic content fingerprints and MinHash signatures.

The fingerprint is the SHA-256 of case-folded, whitespace-collapsed canonical
text. MinHash uses word shingles and a deterministic family of universal
hashes, so signatures are reproducible across processes without a client-side
random seed (D-042).
"""

from __future__ import annotations

import hashlib
import re
from collections.abc import Sequence

from rag.domain.dedupe import DuplicateConfig

_WHITESPACE = re.compile(r"\s+")
_WORD = re.compile(r"\w+", re.UNICODE)
_PRIME = (1 << 61) - 1


def content_fingerprint(text: str) -> str | None:
    """Return the L2 fingerprint, or None when the document has no text."""
    collapsed = _WHITESPACE.sub(" ", text.casefold()).strip()
    if not collapsed:
        return None
    return hashlib.sha256(collapsed.encode("utf-8")).hexdigest()


def word_shingles(text: str, words: int) -> tuple[str, ...]:
    """Return overlapping word shingles from case-folded text."""
    if words < 1:
        raise ValueError("A shingle must contain at least one word.")
    tokens = _WORD.findall(text.casefold())
    if len(tokens) < words:
        return ()
    return tuple(
        " ".join(tokens[index : index + words]) for index in range(len(tokens) - words + 1)
    )


def minhash_signature(text: str, config: DuplicateConfig) -> tuple[int, ...]:
    """Build a deterministic MinHash signature over word shingles."""
    shingles = word_shingles(text, config.shingle_words)
    if not shingles:
        return ()
    values = tuple(_shingle_hash(shingle) for shingle in shingles)
    return tuple(
        min((a * value + b) % _PRIME for value in values)
        for a, b in _coefficients(config.minhash_perms)
    )


def jaccard_estimate(left: Sequence[int], right: Sequence[int]) -> float:
    """Estimate Jaccard similarity from two equal-length signatures."""
    if not left or not right or len(left) != len(right):
        return 0.0
    shared = sum(one == two for one, two in zip(left, right, strict=True))
    return shared / len(left)


def _shingle_hash(shingle: str) -> int:
    digest = hashlib.blake2b(shingle.encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(digest, "big")


def _coefficients(count: int) -> tuple[tuple[int, int], ...]:
    result: list[tuple[int, int]] = []
    for index in range(count):
        seed = hashlib.blake2b(index.to_bytes(8, "big"), digest_size=16).digest()
        a = int.from_bytes(seed[:8], "big") % (_PRIME - 1) + 1
        b = int.from_bytes(seed[8:], "big") % _PRIME
        result.append((a, b))
    return tuple(result)


__all__ = ["content_fingerprint", "jaccard_estimate", "minhash_signature", "word_shingles"]
