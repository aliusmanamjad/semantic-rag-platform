"""Unit tests for document-domain query expansion."""

from __future__ import annotations

import pytest

from rag.services import expand_query_text, split_query_variants

pytestmark = pytest.mark.unit

PERGOLA = ("pergola", "paragola", "pargola")
SUNSHADE = ("sunshade", "sun shade", "chhajja")


def test_no_groups_leaves_question_unchanged() -> None:
    assert expand_query_text(question="sunshade rule", groups=()) == "sunshade rule"


def test_misspelling_triggers_the_canonical_spelling() -> None:
    expanded = expand_query_text(question="what is the paragola rule", groups=(PERGOLA,))
    assert expanded == "what is the paragola rule pergola"


def test_two_word_member_matches_and_adds_canonical() -> None:
    expanded = expand_query_text(question="sun shade over front", groups=(SUNSHADE,))
    assert expanded == "sun shade over front sunshade"


def test_plural_variant_triggers_canonical() -> None:
    expanded = expand_query_text(question="chhajjas are allowed?", groups=(SUNSHADE,))
    assert expanded == "chhajjas are allowed? sunshade"


def test_plural_canonical_adds_nothing() -> None:
    question = "sunshades rule for front and rear"
    assert expand_query_text(question=question, groups=(SUNSHADE,)) == question


def test_canonical_already_present_adds_nothing() -> None:
    assert expand_query_text(question="pergola rule", groups=(PERGOLA,)) == "pergola rule"


def test_unrelated_question_is_untouched() -> None:
    question = "parking requirement for apartments"
    assert expand_query_text(question=question, groups=(PERGOLA, SUNSHADE)) == question


def test_empty_question_is_untouched() -> None:
    assert expand_query_text(question="", groups=(PERGOLA,)) == ""


def test_subqueries_include_or_alternatives_and_lean_variant() -> None:
    variants = split_query_variants(
        question="what is the sunshade or paragola rule", max_subqueries=4
    )
    assert variants[0] == "what is the sunshade or paragola rule"
    assert "sunshade paragola rule" in variants
    assert "what is the sunshade" in variants
    assert "paragola rule" in variants


def test_subqueries_respect_the_cap() -> None:
    variants = split_query_variants(question="sunshade or pergola or canopy", max_subqueries=2)
    assert len(variants) == 2


def test_subqueries_of_an_empty_question_are_empty() -> None:
    assert split_query_variants(question="  ", max_subqueries=4) == ()
