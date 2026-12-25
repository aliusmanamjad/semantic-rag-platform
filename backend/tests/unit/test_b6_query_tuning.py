"""Unit tests for query-shape-aware retrieval tuning (B6)."""

from __future__ import annotations

import pytest

from rag.domain.retrieval import RetrievalConfig
from rag.services import adapt_retrieval_config, trim_question_for_embedding

pytestmark = pytest.mark.unit

CONFIG = RetrievalConfig(top_k=5, min_score=0.8, ef_search=64, context_max_chars=1000)


def test_short_question_keeps_a_tight_list() -> None:
    tuned = adapt_retrieval_config(question="W-2?", config=CONFIG)

    assert tuned.top_k == 3
    assert tuned.min_score == CONFIG.min_score


def test_vague_question_widens_recall_and_softens_threshold() -> None:
    tuned = adapt_retrieval_config(question="How do I fix it?", config=CONFIG)

    assert tuned.top_k == 10
    assert tuned.min_score == pytest.approx(0.7)


def test_very_long_question_widens_recall_only() -> None:
    long_question = " ".join(["context sentence about the policy"] * 20)

    tuned = adapt_retrieval_config(question=long_question, config=CONFIG)

    assert tuned.top_k == 10
    assert tuned.min_score == CONFIG.min_score


def test_specific_question_is_unchanged() -> None:
    tuned = adapt_retrieval_config(
        question="What is the retention policy for tax records?", config=CONFIG
    )

    assert tuned == CONFIG


def test_softened_threshold_never_goes_negative() -> None:
    low = RetrievalConfig(top_k=5, min_score=0.05, ef_search=64, context_max_chars=1000)

    tuned = adapt_retrieval_config(question="Could you please tell me more about it?", config=low)

    assert tuned.min_score == 0.0


def test_trim_keeps_short_questions_intact() -> None:
    question = "What is the retention policy?"

    assert trim_question_for_embedding(question=question) == question


def test_trim_keeps_head_and_tail_of_long_questions() -> None:
    question = "START " + "filler " * 400 + "END the actual ask?"

    trimmed = trim_question_for_embedding(question=question)

    assert len(trimmed) <= 1200
    assert trimmed.startswith("START")
    assert trimmed.endswith("END the actual ask?")
    assert " ... " in trimmed
