"""Sentence-level grounding verification for generated answers.

The prompt asks the model to cite retrieved chunks inline. This module checks
the answer against the evidence instead of trusting it: every claim sentence
must carry at least one citation that resolves to a retrieved chunk, and the
sentence must share enough content with the cited text to count as supported.

Markdown structure (headings, table headers/separators, fence delimiters) is
layout, not a claim: it is skipped by the checks and preserved when uncited
claims are pruned in strict mode.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from uuid import UUID

from rag.answers.citation_filter import normalize_citations
from rag.answers.layout import claim_units, plan_text, reconstruct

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
    # True when the citation was inherited from a following sentence (lists).
    inherited: bool = False


@dataclass(frozen=True, slots=True)
class GroundingReport:
    """All sentence verdicts for one answer."""

    checks: tuple[SentenceCheck, ...]
    # Answer text keeping structural layout and only cited claim units.
    retained: str = ""

    @property
    def supported(self) -> tuple[str, ...]:
        return tuple(check.sentence for check in self.checks if check.supported)

    @property
    def unsupported(self) -> tuple[str, ...]:
        return tuple(check.sentence for check in self.checks if not check.supported)

    @property
    def uncited(self) -> tuple[str, ...]:
        """Sentences with no citation at all (own or inherited): the hard violation."""
        return tuple(check.sentence for check in self.checks if not check.cited)

    @property
    def needs_citation(self) -> bool:
        """True when a sentence leans on a citation inherited from a later one."""
        return any(check.inherited for check in self.checks)

    @property
    def weakly_supported(self) -> tuple[str, ...]:
        """Cited sentences whose wording barely overlaps the cited text."""
        return tuple(check.sentence for check in self.checks if check.cited and not check.supported)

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
    plans = plan_text(normalize_citations(answer))
    units = claim_units(plans)
    cited_by_unit: list[tuple[UUID, ...]] = [_cited_ids(unit, evidence) for unit in units]
    inherited = [False] * len(units)
    # A citation at the end of a list covers the items above it, so a sentence
    # without one inherits the next citation further down. Structural lines are
    # not units, so headings never take part in citation inheritance.
    upcoming: tuple[UUID, ...] = ()
    for index in range(len(units) - 1, -1, -1):
        if cited_by_unit[index]:
            upcoming = cited_by_unit[index]
        elif upcoming:
            cited_by_unit[index] = upcoming
            inherited[index] = True
    checks: list[SentenceCheck] = []
    cited_flags: list[bool] = []
    for index, sentence in enumerate(units):
        cited = cited_by_unit[index]
        overlap = _overlap(sentence, cited, evidence)
        checks.append(
            SentenceCheck(
                sentence=sentence,
                cited=cited,
                overlap=overlap,
                supported=bool(cited) and overlap >= support_threshold,
                inherited=inherited[index],
            )
        )
        cited_flags.append(bool(cited))
    return GroundingReport(checks=tuple(checks), retained=reconstruct(plans, cited_flags))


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
    tokens = content_tokens(_CITATION.sub(" ", sentence))
    if not cited or not tokens:
        return 0.0
    reference = content_tokens(" ".join(evidence[chunk_id] for chunk_id in cited))
    return len(tokens & reference) / len(tokens)
