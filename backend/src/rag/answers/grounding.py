"""Sentence-level grounding verification for generated answers.

The prompt asks the model to cite retrieved chunks inline. This module checks
the answer against the evidence instead of trusting it: every claim sentence
must carry at least one citation that resolves to a retrieved chunk, and the
sentence must share enough content with the cited text to count as supported.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from uuid import UUID

__all__ = [
    "GroundingReport",
    "SentenceCheck",
    "content_tokens",
    "split_sentences",
    "verify_answer",
]

_CITATION = re.compile(r"\[([0-9a-fA-F-]{36})\]")
_SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+|\n+")
_TOKEN = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset(
    {
        "the",
        "and",
        "for",
        "are",
        "but",
        "not",
        "you",
        "all",
        "any",
        "can",
        "had",
        "her",
        "his",
        "was",
        "one",
        "our",
        "out",
        "has",
        "have",
        "that",
        "this",
        "with",
        "from",
        "they",
        "will",
        "would",
        "there",
        "their",
        "what",
        "which",
        "when",
        "where",
        "who",
        "how",
        "its",
        "into",
        "than",
        "then",
        "them",
        "also",
        "been",
        "being",
        "does",
        "did",
        "may",
        "might",
        "must",
        "shall",
        "should",
        "could",
        "about",
        "after",
        "before",
        "under",
        "over",
        "such",
        "only",
    }
)


@dataclass(frozen=True, slots=True)
class SentenceCheck:
    """One sentence of the answer and whether the cited evidence supports it."""

    sentence: str
    cited: tuple[UUID, ...]
    overlap: float
    supported: bool


@dataclass(frozen=True, slots=True)
class GroundingReport:
    """All sentence verdicts for one answer."""

    checks: tuple[SentenceCheck, ...]

    @property
    def supported(self) -> tuple[str, ...]:
        return tuple(check.sentence for check in self.checks if check.supported)

    @property
    def unsupported(self) -> tuple[str, ...]:
        return tuple(check.sentence for check in self.checks if not check.supported)

    @property
    def fully_grounded(self) -> bool:
        return bool(self.checks) and all(check.supported for check in self.checks)


def split_sentences(text: str) -> tuple[str, ...]:
    """Split on sentence punctuation or newlines, dropping blank fragments."""
    return tuple(part.strip() for part in _SENTENCE_BREAK.split(text) if part.strip())


def content_tokens(text: str) -> frozenset[str]:
    """Lowercase alphanumeric tokens that carry meaning (no stopwords, length > 2)."""
    return frozenset(
        token
        for token in _TOKEN.findall(text.lower())
        if len(token) > 2 and token not in _STOPWORDS
    )


def verify_answer(
    answer: str,
    evidence: dict[UUID, str],
    *,
    support_threshold: float,
) -> GroundingReport:
    """Check every sentence for a valid citation and lexical support.

    `evidence` maps retrieved chunk ids to their text. A sentence is supported
    when it cites at least one known chunk and the share of its content tokens
    found in the cited text reaches `support_threshold`.
    """
    checks: list[SentenceCheck] = []
    for sentence in split_sentences(answer):
        cited = _cited_ids(sentence, evidence)
        overlap = _overlap(sentence, cited, evidence)
        supported = bool(cited) and overlap >= support_threshold
        checks.append(
            SentenceCheck(sentence=sentence, cited=cited, overlap=overlap, supported=supported)
        )
    return GroundingReport(checks=tuple(checks))


def _cited_ids(sentence: str, evidence: dict[UUID, str]) -> tuple[UUID, ...]:
    cited: list[UUID] = []
    for match in _CITATION.finditer(sentence):
        try:
            chunk_id = UUID(match.group(1))
        except ValueError:
            continue
        if chunk_id in evidence and chunk_id not in cited:
            cited.append(chunk_id)
    return tuple(cited)


def _overlap(sentence: str, cited: tuple[UUID, ...], evidence: dict[UUID, str]) -> float:
    tokens = content_tokens(sentence)
    if not cited or not tokens:
        return 0.0
    reference = content_tokens(" ".join(evidence[chunk_id] for chunk_id in cited))
    return len(tokens & reference) / len(tokens)
