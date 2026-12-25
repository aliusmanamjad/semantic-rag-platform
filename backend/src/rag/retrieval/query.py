"""Query-shape-aware retrieval tuning for short, vague and very long questions."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import replace

from rag.domain.retrieval import RetrievalConfig

_WORD = re.compile(r"[a-z0-9]+")

# Tokens that carry little topical signal on their own.
_VAGUE_TOKENS = frozenset(
    {
        "a",
        "about",
        "an",
        "and",
        "anything",
        "are",
        "can",
        "check",
        "could",
        "details",
        "did",
        "do",
        "does",
        "explain",
        "find",
        "for",
        "from",
        "give",
        "have",
        "help",
        "how",
        "i",
        "in",
        "info",
        "information",
        "is",
        "it",
        "me",
        "more",
        "of",
        "on",
        "or",
        "please",
        "show",
        "something",
        "tell",
        "that",
        "the",
        "there",
        "this",
        "to",
        "what",
        "when",
        "where",
        "which",
        "who",
        "why",
        "with",
        "you",
    }
)

_SHORT_MAX_WORDS = 3
_LONG_MIN_CHARS = 400
_VAGUE_CONTENT_RATIO = 0.25
_EMBED_MAX_CHARS = 1200
_ALTERNATIVES = re.compile(r"\s+or\s+", re.IGNORECASE)


def content_words(question: str) -> tuple[str, ...]:
    """Return the words of a question that carry topical signal."""
    return tuple(word for word in _WORD.findall(question.lower()) if word not in _VAGUE_TOKENS)


def expand_query(
    question: str, groups: Sequence[Sequence[str]] = ()
) -> str:
    """Append the canonical spelling for each synonym group the question hits.

    The first member of a group is its canonical term. Matching is token-based,
    so the one-word form ``sunshade`` and the two-word form ``sun shade`` match
    regardless of how a member is written. If any member appears, the canonical
    term is appended unless it already does. Unmatched questions are returned
    unchanged; the original text is always kept intact.
    """
    tokens = tuple(_WORD.findall(question.lower()))
    if not tokens or not groups:
        return question
    additions: list[str] = []
    for group in groups:
        members = [tuple(_WORD.findall(member.lower())) for member in group]
        members = [member for member in members if member]
        if len(members) < 2:
            continue
        canonical = members[0]
        if _contains(tokens, canonical):
            continue
        if any(_contains(tokens, member) for member in members[1:]):
            additions.append(" ".join(canonical))
    if not additions:
        return question
    return f"{question} {' '.join(additions)}"


def split_subqueries(question: str, *, max_subqueries: int = 4) -> tuple[str, ...]:
    """Return the question plus its 'or' alternatives and a stopword-free variant.

    ``or`` introduces alternatives ("sunshade or pergola"), so each side is a
    useful independent query; ``and`` usually joins parts of one question and is
    not split. The lean variant drops words that carry no topical signal.
    """
    base = " ".join(question.split())
    if not base:
        return ()
    variants: list[str] = [base]
    lean = " ".join(content_words(base))
    if lean and lean != base.lower():
        variants.append(lean)
    variants.extend(part.strip(" ,;.?!") for part in _ALTERNATIVES.split(base))
    unique: list[str] = []
    seen: set[str] = set()
    for variant in variants:
        key = variant.lower()
        if variant and key not in seen:
            seen.add(key)
            unique.append(variant)
    return tuple(unique[:max_subqueries])


def _contains(tokens: tuple[str, ...], needle: tuple[str, ...]) -> bool:
    width = len(needle)
    if width == 0 or width > len(tokens):
        return False
    return any(
        all(_token_matches(tokens[index + offset], needle[offset]) for offset in range(width))
        for index in range(len(tokens) - width + 1)
    )


def _token_matches(left: str, right: str) -> bool:
    """Exact match, or a plural/inflected form sharing a long enough stem."""
    if left == right:
        return True
    shorter, longer = sorted((left, right), key=len)
    return len(shorter) >= 4 and longer.startswith(shorter)


def is_vague(question: str) -> bool:
    """A question is vague when nearly all of its words are generic."""
    words = _WORD.findall(question.lower())
    if not words:
        return True
    content = content_words(question)
    return not content or len(content) / len(words) < _VAGUE_CONTENT_RATIO


def adapt_config(question: str, config: RetrievalConfig, *, max_top_k: int = 20) -> RetrievalConfig:
    """Reshape retrieval parameters to the question's length and specificity.

    Short questions are exact-match friendly and need a tight list. Vague and
    very long questions need recall: more candidates, and a softer threshold
    for vague ones because their embedding is less discriminative.
    """
    words = _WORD.findall(question.lower())
    if len(words) <= _SHORT_MAX_WORDS:
        return replace(config, top_k=max(1, min(config.top_k, 3)))
    if len(question) >= _LONG_MIN_CHARS:
        return replace(config, top_k=min(max_top_k, config.top_k * 2))
    if is_vague(question):
        return replace(
            config,
            top_k=min(max_top_k, config.top_k * 2),
            min_score=max(0.0, round(config.min_score - 0.1, 4)),
        )
    return config


def trim_for_embedding(question: str, *, max_chars: int = _EMBED_MAX_CHARS) -> str:
    """Keep head and tail of an over-long question; the actual ask is often last."""
    if len(question) <= max_chars:
        return question
    head = question[: max_chars // 3].rstrip()
    tail = question[len(question) - (max_chars - len(head) - 5) :].lstrip()
    return f"{head} ... {tail}"


__all__ = [
    "adapt_config",
    "content_words",
    "expand_query",
    "is_vague",
    "split_subqueries",
    "trim_for_embedding",
]
