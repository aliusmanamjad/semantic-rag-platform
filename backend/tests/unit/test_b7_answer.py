"""Unit tests for framework-free grounded answer generation (B7)."""

from __future__ import annotations

import uuid

import pytest

from rag.domain.answer import (
    AnswerConfig,
    ChatRole,
    ChatTurn,
    ConfidenceLevel,
    EvidenceLevel,
    RagEventType,
)
from rag.domain.llm import LlmConfig
from rag.domain.retrieval import RetrievedChunk
from rag.prompts import load_prompt
from rag.services import create_answer_service, rewrite_followup, stream_answer
from tests.b7_support import FakeLlmProvider

pytestmark = pytest.mark.unit

_CHUNK_ID = uuid.UUID("11111111-2222-3333-4444-555555555555")


def _config(*, rewrite: bool = False) -> AnswerConfig:
    return AnswerConfig(
        answer_prompt=load_prompt("answer-v1.txt"),
        no_answer_prompt=load_prompt("no-answer-v1.txt"),
        rewrite_prompt=load_prompt("rewrite-v1.txt"),
        context_max_chars=2000,
        history_turns=4,
        rewrite_enabled=rewrite,
    )


def _llm() -> LlmConfig:
    return LlmConfig(model_id="fake-model", temperature=0.1, max_tokens=100)


def _chunk() -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=_CHUNK_ID,
        document_id=uuid.uuid4(),
        version_id=uuid.uuid4(),
        document_name="Policy.pdf",
        page=3,
        text="The retained evidence is immutable.",
        score=0.9,
    )


def test_no_evidence_never_calls_llm() -> None:
    provider = FakeLlmProvider(["should not be used"])
    service = create_answer_service(config=_config(), llm_config=_llm(), provider=provider)

    events = list(stream_answer(service=service, question="q?", chunks=(), history=()))

    assert [event.type for event in events] == [RagEventType.SOURCES, RagEventType.DONE]
    assert events[-1].answer is not None
    assert events[-1].answer.evidence_level is EvidenceLevel.NO_EVIDENCE
    assert events[-1].answer.confidence is ConfidenceLevel.LOW
    assert provider.calls == []


def test_valid_citation_is_grounded_and_evidence_is_untrusted() -> None:
    provider = FakeLlmProvider([f"The retained evidence is immutable [{_CHUNK_ID}]."])
    service = create_answer_service(config=_config(), llm_config=_llm(), provider=provider)

    answer = service.answer("What is retained?", (_chunk(),), ())

    assert answer.evidence_level is EvidenceLevel.GROUNDED
    assert answer.confidence is ConfidenceLevel.HIGH
    assert answer.sources[0].chunk_id == _CHUNK_ID
    system, user = provider.calls[0][0]
    assert "<evidence>" in system.content
    assert "The retained evidence is immutable." in system.content
    assert user.content == "What is retained?"


def test_invalid_citation_is_removed_and_answer_is_uncertain() -> None:
    unknown = uuid.uuid4()
    provider = FakeLlmProvider(
        [f"The retained evidence is immutable [{_CHUNK_ID}] and invented [{unknown}]."]
    )
    service = create_answer_service(config=_config(), llm_config=_llm(), provider=provider)

    answer = service.answer("q?", (_chunk(),), ())

    assert answer.evidence_level is EvidenceLevel.UNCERTAIN
    assert answer.confidence is ConfidenceLevel.MEDIUM
    assert str(unknown) not in answer.answer
    assert str(_CHUNK_ID) in answer.answer


def test_strict_mode_drops_uncited_sentences() -> None:
    provider = FakeLlmProvider(
        [f"The retained evidence is immutable [{_CHUNK_ID}]. An uncited claim follows."]
    )
    service = create_answer_service(config=_config(), llm_config=_llm(), provider=provider)

    answer = service.answer("q?", (_chunk(),), ())

    assert "uncited claim" not in answer.answer
    assert "immutable" in answer.answer
    assert answer.evidence_level is EvidenceLevel.UNCERTAIN
    assert answer.confidence is ConfidenceLevel.MEDIUM
    assert answer.retrieval_meta["uncited_sentences"] == 1


def test_strict_mode_keeps_chat_layout_when_pruning_uncited_claims() -> None:
    provider = FakeLlmProvider(
        [
            "### Retention\n"
            f"- The retained evidence is immutable [{_CHUNK_ID}].\n"
            "- An uncited trailing claim."
        ]
    )
    service = create_answer_service(config=_config(), llm_config=_llm(), provider=provider)

    answer = service.answer("q?", (_chunk(),), ())

    assert "### Retention" in answer.answer
    assert f"- The retained evidence is immutable [{_CHUNK_ID}]." in answer.answer
    assert "An uncited trailing claim." not in answer.answer
    assert answer.evidence_level is EvidenceLevel.UNCERTAIN
    assert answer.confidence is ConfidenceLevel.MEDIUM
    assert answer.retrieval_meta["uncited_sentences"] == 1


def test_markdown_table_chart_and_flow_answer_stays_grounded() -> None:
    raw = (
        "### Retention\n"
        "| Claim | Status |\n"
        "| --- | --- |\n"
        f"| The retained evidence | Immutable [{_CHUNK_ID}] |\n\n"
        "```chart\n"
        f"Retained evidence: 1 [{_CHUNK_ID}]\n"
        "```\n\n"
        "```flow\n"
        f"Retained evidence [{_CHUNK_ID}] -> Immutable evidence [{_CHUNK_ID}]\n"
        "```"
    )
    provider = FakeLlmProvider([raw])
    service = create_answer_service(config=_config(), llm_config=_llm(), provider=provider)

    answer = service.answer("q?", (_chunk(),), ())

    assert answer.evidence_level is EvidenceLevel.GROUNDED
    assert answer.confidence is ConfidenceLevel.HIGH
    assert answer.answer == raw
    assert "| --- | --- |" in answer.answer
    assert "```chart" in answer.answer
    assert "```flow" in answer.answer


def test_strict_mode_keeps_cited_but_paraphrased_sentences() -> None:
    provider = FakeLlmProvider([f"Municipal planning duties are broad [{_CHUNK_ID}]."])
    service = create_answer_service(config=_config(), llm_config=_llm(), provider=provider)

    answer = service.answer("q?", (_chunk(),), ())

    assert "Municipal planning duties" in answer.answer
    assert answer.evidence_level is EvidenceLevel.UNCERTAIN
    assert answer.confidence is ConfidenceLevel.LOW
    assert answer.retrieval_meta["weakly_supported_sentences"] == 1


def test_strict_mode_keeps_an_uncited_answer_as_uncertain() -> None:
    provider = FakeLlmProvider(["Completely unrelated statement."])
    service = create_answer_service(config=_config(), llm_config=_llm(), provider=provider)

    answer = service.answer("q?", (_chunk(),), ())

    assert answer.answer == "Completely unrelated statement."
    assert answer.evidence_level is EvidenceLevel.UNCERTAIN
    assert answer.confidence is ConfidenceLevel.LOW
    assert answer.retrieval_meta["uncited_sentences"] == 1


def test_empty_model_output_falls_back_to_the_no_answer_text() -> None:
    provider = FakeLlmProvider([""])
    service = create_answer_service(config=_config(), llm_config=_llm(), provider=provider)

    answer = service.answer("q?", (_chunk(),), ())

    assert answer.answer == load_prompt("no-answer-v1.txt").strip()
    assert answer.evidence_level is EvidenceLevel.UNCERTAIN
    assert answer.confidence is ConfidenceLevel.LOW


def test_refusal_with_evidence_falls_back_to_a_hedged_excerpt() -> None:
    provider = FakeLlmProvider([load_prompt("no-answer-v1.txt").strip()])
    service = create_answer_service(config=_config(), llm_config=_llm(), provider=provider)

    answer = service.answer("q?", (_chunk(),), ())

    assert answer.answer != load_prompt("no-answer-v1.txt").strip()
    assert "closest passage" in answer.answer
    assert "The retained evidence is immutable." in answer.answer
    assert str(_CHUNK_ID) in answer.answer
    assert answer.evidence_level is EvidenceLevel.UNCERTAIN
    assert answer.confidence is ConfidenceLevel.LOW
    assert answer.retrieval_meta["fallback"] == "extractive"


def test_tokens_stream_incrementally_without_invented_citations() -> None:
    unknown = uuid.uuid4()
    provider = FakeLlmProvider([f"Known [{_CHUNK_ID}] invented [{unknown}] end."])
    service = create_answer_service(config=_config(), llm_config=_llm(), provider=provider)

    events = list(stream_answer(service=service, question="q?", chunks=(_chunk(),), history=()))
    tokens = [event.delta for event in events if event.type is RagEventType.TOKEN]
    final = events[-1].answer

    assert len(tokens) > 1
    assert str(_CHUNK_ID) in "".join(tokens)
    assert str(unknown) not in "".join(tokens)
    assert final is not None
    assert str(unknown) not in final.answer
    assert final.evidence_level is EvidenceLevel.UNCERTAIN


def test_followup_rewrite_uses_history() -> None:
    provider = FakeLlmProvider(["Standalone policy question?", f"Answer [{_CHUNK_ID}]"])
    service = create_answer_service(
        config=_config(rewrite=True), llm_config=_llm(), provider=provider
    )
    history = (ChatTurn(ChatRole.USER, "What about it?"),)

    rewritten = rewrite_followup(service=service, question="and retention?", history=history)

    assert rewritten == "Standalone policy question?"
    assert provider.calls[0][0][0].role == "system"


def _critique_config() -> AnswerConfig:
    return AnswerConfig(
        answer_prompt=load_prompt("answer-v1.txt"),
        no_answer_prompt=load_prompt("no-answer-v1.txt"),
        rewrite_prompt=load_prompt("rewrite-v1.txt"),
        context_max_chars=2000,
        history_turns=4,
        rewrite_enabled=False,
        critique_enabled=True,
        critique_prompt=load_prompt("revise-v1.txt"),
    )


def test_critique_streams_only_the_revised_answer() -> None:
    provider = FakeLlmProvider(
        ["draft without citation", f"The retained evidence is immutable [{_CHUNK_ID}]."]
    )
    service = create_answer_service(config=_critique_config(), llm_config=_llm(), provider=provider)

    events = list(
        stream_answer(service=service, question="What is retained?", chunks=(_chunk(),), history=())
    )
    tokens = "".join(event.delta for event in events if event.type is RagEventType.TOKEN)

    assert "draft without citation" not in tokens
    assert str(_CHUNK_ID) in tokens
    assert len(provider.calls) == 2
    system, user = provider.calls[1][0]
    assert "draft without citation" in system.content
    assert "The retained evidence is immutable." in system.content
    assert user.content == "What is retained?"
