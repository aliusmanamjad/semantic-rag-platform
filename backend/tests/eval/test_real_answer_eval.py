"""Opt-in real-corpus answer-quality eval over the live stack.

The harness calls the running API over HTTP (real Postgres, real embeddings and
the real LLM) and checks the grounding invariants plus required facts. It never
opens a database connection, so it cannot damage a development or evidence
database (D-070).

Run it explicitly:

    REAL_ANSWER_EVAL=1 REAL_ANSWER_EMAIL=... REAL_ANSWER_PASSWORD=... \
    uv run --group dev pytest tests/eval/test_real_answer_eval.py -q -s

Optional: REAL_ANSWER_BASE_URL (default http://127.0.0.1:8000),
REAL_ANSWER_REPORT (default backend/.eval/reports/real_answer_report.json),
REAL_ANSWER_PROMPT_VERSION (label used in the report).
"""

from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any

import httpx
import pytest

pytestmark = [
    pytest.mark.eval,
    pytest.mark.skipif(
        os.environ.get("REAL_ANSWER_EVAL") != "1",
        reason="opt-in real answer eval; set REAL_ANSWER_EVAL=1",
    ),
]

_CASES = Path(__file__).with_name("lda_answer_cases.json")
_BACKEND = Path(__file__).resolve().parents[2]
_REPORT = Path(
    os.environ.get(
        "REAL_ANSWER_REPORT", str(_BACKEND / ".eval" / "reports" / "real_answer_report.json")
    )
)
_CITATION = re.compile(r"\[([0-9a-fA-F-]{36})\]")

# Quality gate for the answer prompt and retrieval settings. Structural
# invariants are asserted for every case; these ratios gate the eval set.
_MIN_GROUNDED_FRACTION = 0.9
_MIN_FACT_FRACTION = 0.8
_MIN_NO_EVIDENCE_FRACTION = 1.0


def _load_cases() -> list[dict[str, Any]]:
    return list(json.loads(_CASES.read_text(encoding="utf-8"))["cases"])


def _login(client: httpx.Client) -> None:
    email = os.environ.get("REAL_ANSWER_EMAIL", "")
    password = os.environ.get("REAL_ANSWER_PASSWORD", "")
    if not email or not password:
        pytest.skip("Set REAL_ANSWER_EMAIL and REAL_ANSWER_PASSWORD to run the real answer eval.")
    response = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    response.raise_for_status()


def _ask(client: httpx.Client, question: str) -> dict[str, Any]:
    """Return the final answer event, asserting the stream completed."""
    final: dict[str, Any] | None = None
    with client.stream("POST", "/api/v1/rag/chat", json={"question": question}) as response:
        response.raise_for_status()
        for line in response.iter_lines():
            if not line.startswith("data: "):
                continue
            event = json.loads(line[len("data: ") :])
            if event.get("type") == "error":
                raise AssertionError(f"The chat stream failed: {event}")
            if event.get("type") == "done":
                final = event["answer"]
    if final is None:
        raise AssertionError("The chat stream ended without a done event.")
    return final


def _facts(answer: str, groups: list[list[str]]) -> tuple[list[str], list[str]]:
    lowered = answer.lower()
    satisfied: list[str] = []
    missing: list[str] = []
    for alternatives in groups:
        if any(alternative.lower() in lowered for alternative in alternatives):
            satisfied.append("/".join(alternatives))
        else:
            missing.append("/".join(alternatives))
    return satisfied, missing


def test_lda_answer_quality() -> None:
    cases = _load_cases()
    base_url = os.environ.get("REAL_ANSWER_BASE_URL", "http://127.0.0.1:8000")
    results: list[dict[str, Any]] = []
    answerable = 0
    grounded = 0
    facts_passed = 0
    unanswerable = 0
    no_evidence = 0

    with httpx.Client(
        base_url=base_url,
        timeout=180.0,
        # Cookie-authenticated unsafe requests must carry a same-origin
        # Origin header, exactly like the browser does.
        headers={"Origin": base_url},
    ) as client:
        _login(client)
        for case in cases:
            final = _ask(client, str(case["question"]))
            answer = str(final["answer"])
            sources = list(final.get("sources", []))
            source_ids = {str(source["chunk_id"]) for source in sources}
            cited = set(_CITATION.findall(answer))
            evidence_level = str(final["evidence_level"])
            kind = str(case["kind"])
            satisfied, missing = _facts(answer, list(case["facts"]))
            case_passed = evidence_level == "GROUNDED" and not missing

            # Structural invariants: never accept a fabricated citation and
            # never accept evidence-free answers with sources attached.
            assert cited <= source_ids, case["id"]
            if evidence_level == "GROUNDED":
                assert cited, case["id"]
            if kind == "unanswerable":
                unanswerable += 1
                assert evidence_level == "NO_EVIDENCE", case["id"]
                assert not sources, case["id"]
                no_evidence += 1
            elif kind == "answerable":
                answerable += 1
                grounded += evidence_level == "GROUNDED"
                facts_passed += case_passed

            results.append(
                {
                    "id": case["id"],
                    "kind": kind,
                    "question": case["question"],
                    "evidence_level": evidence_level,
                    "passed": case_passed,
                    "missing_facts": missing,
                    "satisfied_facts": satisfied,
                    "answer": answer,
                    "sources": sources,
                    "retrieval_meta": final.get("retrieval_meta", {}),
                }
            )

    report = {
        "prompt_version": os.environ.get("REAL_ANSWER_PROMPT_VERSION", "unknown"),
        "base_url": base_url,
        "model": os.environ.get("REAL_ANSWER_MODEL", "unknown"),
        "summary": {
            "answerable": answerable,
            "grounded": grounded,
            "fact_passed": facts_passed,
            "unanswerable": unanswerable,
            "no_evidence": no_evidence,
            "grounded_fraction": grounded / answerable if answerable else 0.0,
            "fact_fraction": facts_passed / answerable if answerable else 0.0,
            "no_evidence_fraction": no_evidence / unanswerable if unanswerable else 0.0,
        },
        "cases": results,
    }
    _REPORT.parent.mkdir(parents=True, exist_ok=True)
    _REPORT.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report["summary"], indent=2))
    for result in results:
        if not result["passed"]:
            print(f"MISS {result['id']}: {result['missing_facts']} :: {result['answer'][:400]}")

    assert report["summary"]["grounded_fraction"] >= _MIN_GROUNDED_FRACTION
    assert report["summary"]["fact_fraction"] >= _MIN_FACT_FRACTION
    assert report["summary"]["no_evidence_fraction"] >= _MIN_NO_EVIDENCE_FRACTION
