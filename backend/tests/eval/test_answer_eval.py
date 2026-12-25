"""Reproducible B7 grounded-answer eval recorded in DEVELOPMENT_LOG.md."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest

from rag.domain.answer import AnswerConfig, ChatRole, ChatTurn, ConfidenceLevel, EvidenceLevel
from rag.domain.llm import LlmConfig
from rag.domain.retrieval import RetrievedChunk
from rag.prompts import load_prompt
from rag.services import create_answer_service, rewrite_followup
from tests.b7_support import FakeLlmProvider

pytestmark = pytest.mark.eval

_CASES = Path(__file__).with_name("answer_cases.json")
_DOCUMENT_ID = uuid.UUID("aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee")
_VERSION_ID = uuid.UUID("bbbbbbbb-cccc-dddd-eeee-ffffffffffff")


def _chunk(case: dict[str, object]) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=uuid.UUID(str(case["chunk_id"])),
        document_id=_DOCUMENT_ID,
        version_id=_VERSION_ID,
        document_name="Eval document",
        page=int(case["page"]),
        text=str(case["text"]),
        score=float(case["score"]),
    )


def test_answer_eval_set() -> None:
    payload = json.loads(_CASES.read_text(encoding="utf-8"))
    raw_config = payload["config"]
    version = str(raw_config["prompt_version"])
    config = AnswerConfig(
        answer_prompt=load_prompt(f"answer-{version}.txt"),
        no_answer_prompt=load_prompt(f"no-answer-{version}.txt"),
        rewrite_prompt=load_prompt(f"rewrite-{version}.txt"),
        context_max_chars=int(raw_config["context_max_chars"]),
        history_turns=int(raw_config["history_turns"]),
        rewrite_enabled=True,
    )
    llm_config = LlmConfig(
        model_id=str(raw_config["model_id"]),
        temperature=float(raw_config["temperature"]),
        max_tokens=int(raw_config["max_tokens"]),
    )
    grounded = 0
    no_evidence = 0

    for case in payload["cases"]:
        chunks = tuple(_chunk(item) for item in case["chunks"])
        history = tuple(
            ChatTurn(ChatRole(str(item["role"])), str(item["content"])) for item in case["history"]
        )
        provider = FakeLlmProvider(case["llm_answers"])
        service = create_answer_service(config=config, llm_config=llm_config, provider=provider)
        standalone = rewrite_followup(
            service=service, question=str(case["question"]), history=history
        )
        answer = service.answer(standalone, chunks, history, {"eval_case": case["id"]})

        assert answer.evidence_level is EvidenceLevel(str(case["expected_evidence"])), case["id"]
        assert answer.confidence is ConfidenceLevel(str(case["expected_confidence"])), case["id"]
        assert len(provider.calls) == case["expected_llm_calls"], case["id"]
        assert answer.retrieval_meta["eval_case"] == case["id"]
        if chunks:
            assert {"sentences", "uncited_sentences", "weakly_supported_sentences"} <= (
                answer.retrieval_meta.keys()
            )
        for expected in case["contains"]:
            assert expected in answer.answer, case["id"]
        for forbidden in case["absent"]:
            assert forbidden not in answer.answer, case["id"]

        if case.get("delimited_evidence"):
            system = provider.calls[0][0][0].content
            evidence_start = system.index("<evidence>")
            evidence_end = system.index("</evidence>")
            assert evidence_start < system.index(str(case["chunks"][0]["text"])) < evidence_end
        if case.get("expected_rewritten"):
            assert standalone == case["expected_rewritten"]

        if answer.evidence_level is EvidenceLevel.GROUNDED:
            grounded += 1
        if answer.evidence_level is EvidenceLevel.NO_EVIDENCE:
            no_evidence += 1

    assert grounded == 3
    assert no_evidence == 1
