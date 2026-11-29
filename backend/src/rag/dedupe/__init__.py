"""Framework-free duplicate detection helpers."""

from rag.dedupe.detect import analyze_duplicates
from rag.dedupe.fingerprint import (
    content_fingerprint,
    jaccard_estimate,
    minhash_signature,
    word_shingles,
)

__all__ = [
    "analyze_duplicates",
    "content_fingerprint",
    "jaccard_estimate",
    "minhash_signature",
    "word_shingles",
]
