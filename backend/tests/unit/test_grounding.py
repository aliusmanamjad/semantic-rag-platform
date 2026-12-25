"""Unit coverage for sentence-level grounding verification."""

from __future__ import annotations

import uuid

from rag.answers.grounding import content_tokens, split_sentences, verify_answer

_CHUNK = uuid.uuid4()
_EVIDENCE = {
    _CHUNK: "The retention policy is immutable. Original documents are never overwritten.",
}


def test_split_sentences_handles_punctuation_and_newlines() -> None:
    assert split_sentences("First one. Second two!\n\nThird three?") == (
        "First one.",
        "Second two!",
        "Third three?",
    )


def test_content_tokens_drop_stopwords_and_short_words() -> None:
    assert content_tokens("The plot is of an LDA scheme") == frozenset({"plot", "lda", "scheme"})


def test_cited_sentence_with_support_is_grounded() -> None:
    report = verify_answer(
        f"The retention policy is immutable [{_CHUNK}].",
        _EVIDENCE,
        support_threshold=0.3,
    )

    assert report.fully_grounded is True
    check = report.checks[0]
    assert check.cited == (_CHUNK,)
    assert check.overlap >= 0.3


def test_uncited_sentence_is_not_grounded() -> None:
    report = verify_answer("The policy is immutable.", _EVIDENCE, support_threshold=0.3)

    assert report.fully_grounded is False
    assert report.unsupported == ("The policy is immutable.",)
    assert report.checks[0].overlap == 0.0


def test_citation_to_unknown_chunk_does_not_support_the_sentence() -> None:
    report = verify_answer(
        f"Unrelated claim about budgets [{uuid.uuid4()}].",
        _EVIDENCE,
        support_threshold=0.3,
    )

    assert report.fully_grounded is False
    assert report.checks[0].cited == ()


def test_low_overlap_with_cited_text_is_flagged_even_with_citation() -> None:
    report = verify_answer(
        f"Marginal tax brackets changed significantly [{_CHUNK}].",
        _EVIDENCE,
        support_threshold=0.5,
    )

    assert report.checks[0].cited == (_CHUNK,)
    assert report.checks[0].supported is False


def test_fullwidth_brackets_are_normalized() -> None:
    report = verify_answer(
        f"The retention policy is immutable \u3010{_CHUNK}\u3011.",
        _EVIDENCE,
        support_threshold=0.3,
    )

    assert report.checks[0].cited == (_CHUNK,)
    assert report.fully_grounded is True


def test_list_items_inherit_a_trailing_citation() -> None:
    answer = (
        "Coverage:\n"
        "- retention is immutable\n"
        "- original documents are never overwritten\n"
        f"[{_CHUNK}]"
    )
    report = verify_answer(answer, _EVIDENCE, support_threshold=0.3)

    assert report.uncited == ()
    assert all(check.cited == (_CHUNK,) for check in report.checks)
    assert report.checks[0].inherited is True
    assert report.needs_citation is True


def test_markdown_layout_is_not_counted_as_uncited() -> None:
    answer = (
        "## Limits\n\n"
        "| Open space | Limit |\n"
        "| --- | --- |\n"
        f"| The retention policy | immutable [{_CHUNK}] |\n\n"
        "```flow\n"
        f"The retention policy [{_CHUNK}] -> Original documents [{_CHUNK}]\n"
        "```"
    )
    report = verify_answer(answer, _EVIDENCE, support_threshold=0.3)

    assert report.uncited == ()
    assert report.needs_citation is False
    assert [check.sentence for check in report.checks] == [
        "| The retention policy | immutable [" + str(_CHUNK) + "] |",
        f"The retention policy [{_CHUNK}] -> Original documents [{_CHUNK}]",
    ]
    assert report.retained == answer


def test_citation_after_sentence_period_belongs_to_that_sentence() -> None:
    report = verify_answer(
        f"The retention policy is immutable. [{_CHUNK}]",
        _EVIDENCE,
        support_threshold=0.3,
    )

    assert len(report.checks) == 1
    assert report.checks[0].inherited is False
    assert report.needs_citation is False
    assert report.fully_grounded is True


def test_retained_text_preserves_headings_and_list_markers() -> None:
    answer = (
        f"## Rules\n- The retention policy is immutable [{_CHUNK}].\n- An uncited trailing claim."
    )
    report = verify_answer(answer, _EVIDENCE, support_threshold=0.3)

    assert report.uncited == ("An uncited trailing claim.",)
    assert report.retained == (f"## Rules\n- The retention policy is immutable [{_CHUNK}].")
