"""Reproducible B6 retrieval eval recorded in DEVELOPMENT_LOG.md."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest

from rag.domain.retrieval import RetrievalCandidate, RetrievalConfig
from rag.services import rank_retrieval_candidates

pytestmark = pytest.mark.eval

_CASES = Path(__file__).with_name("retrieval_cases.json")
_KB_ID = uuid.UUID("aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee")
_DOCUMENT_ID = uuid.UUID("bbbbbbbb-cccc-dddd-eeee-ffffffffffff")
_VERSION_ID = uuid.UUID("cccccccc-dddd-eeee-ffff-aaaaaaaaaaaa")


def test_retrieval_eval_set() -> None:
    payload = json.loads(_CASES.read_text(encoding="utf-8"))
    raw_config = payload["config"]
    config = RetrievalConfig(
        top_k=raw_config["top_k"],
        min_score=raw_config["min_score"],
        ef_search=raw_config["ef_search"],
        context_max_chars=raw_config["context_max_chars"],
    )
    answerable = 0
    hits = 0
    reciprocal_total = 0.0
    no_evidence_correct = 0
    for case in payload["cases"]:
        candidates = tuple(
            RetrievalCandidate(
                chunk_id=uuid.UUID(item["chunk_id"]),
                document_id=_DOCUMENT_ID,
                version_id=_VERSION_ID,
                document_name="Eval document",
                page=1,
                text="eval passage",
                score=item["score"],
                kb_id=_KB_ID,
            )
            for item in case["candidates"]
        )
        results = rank_retrieval_candidates(candidates=candidates, config=config)
        if case["expect_no_evidence"]:
            assert results == (), case["id"]
            no_evidence_correct += 1
            continue
        answerable += 1
        ranked = [str(item.chunk_id) for item in results]
        relevant = set(case["relevant"])
        positions = [
            index for index, chunk_id in enumerate(ranked, start=1) if chunk_id in relevant
        ]
        assert positions and min(positions) <= config.top_k, case["id"]
        reciprocal_rank = 1 / min(positions)
        hits += 1
        reciprocal_total += reciprocal_rank
        assert reciprocal_rank >= case["min_mrr"], case["id"]
    assert answerable == 2
    assert hits / answerable == 1.0
    assert reciprocal_total / answerable == 0.75
    assert no_evidence_correct == 1
