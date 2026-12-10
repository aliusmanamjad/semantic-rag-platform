# X1 — First vertical slice

v0.4 · 2026-12-09 · Status: **Rerun executed; all seven X1 ACs pass, including X1-AC4 (no-evidence question: no chunks, no LLM call). Awaiting owner approval. Known answer-quality defects are recorded in §12. No prompt, chunking or embedding-model tuning was performed.**

This file scoped `X1` from `COMPLETION_PLAN.md` §3–§5. The execution result is in §10 and in `DEVELOPMENT_LOG.md` (2026-12-08). The slice exercised a real PDF, the real e5 embedding model and the real local LLM.

## 1. Purpose

Prove the whole product path once, with real inputs, inside the existing gate mechanics:

```
real PDF → inbox/upload → VALIDATE → EXTRACT → OCR? → NORMALIZE → DEDUPE → CHUNK → EMBED → INDEX
         → authenticated chat question → retrieval → grounded answer with citations → persisted transcript
```

X1 exists because B1–B7 and D-052 proved each half separately with generated PDFs, deterministic fake vectors and a scripted LLM. No real PDF has ever been ingested locally, and no real embedding model or LLM has produced a product answer (`docs/LOCAL_SOURCE_INVENTORY.md`). X1 closes that gap without adding product features.

## 2. What already exists (do not rebuild)

| Capability | State | Evidence |
|---|---|---|
| Upload, lifecycle, dedupe, chunking, embed/index, filtered retrieval | Implemented | B2–B6 tests; `alembic check` clean at `d0651f2a3b4c` |
| Grounded answers, citation validation, no-evidence path, SSE chat, persistence | Implemented | B7 tests; answer eval 3/3 (D-051) |
| Chat UI against the real API | Verified with fixture data and scripted ports | D-052 live Playwright 3/3 |
| Admin upload, document detail, duplicate review, chat screens | Implemented | F5/F7 Playwright + Vitest |

X1 must reuse these. Rebuilding the RAG pipeline, adding endpoints, changing prompts, or adding a schema migration is out of scope.

## 3. Scope

### In scope

1. Provision one real, owner-supplied PDF in a real knowledge base (default: the configured inbox KB).
2. Run the real worker through `INDEXED` with the configured embedding provider and real OCR binaries if the PDF is scanned.
3. Ask at least three questions in the authenticated chat UI and verify: streamed answer, citation chips pointing at the real document/page, transcript persistence after reload, and one no-evidence question that returns uncertainty without an LLM call.
4. Record retrieval/answer eval output for the real embedding model and note quality observations.
5. Record the source in `docs/LOCAL_SOURCE_INVENTORY.md` (source_id, path, SHA-256, KB, lifecycle state, active version).

### Out of scope

- Document CRUD/purge (X3), LLM registry (X8), chat review/FAQ (X5), runtime config UI (X4), agents/MCP (X9), user CRUD (X2).
- Prompt, chunking, embedding-model or retrieval-threshold changes. If quality is poor, record it; tuning is an eval-gated follow-up, not an X1 edit.
- Website ingestion, dedicated queues, Compose API/worker services, production deployment.

**Approved amendment (2026-12-07):** `LLM_REASONING_EFFORT` was added to the OpenAI-compatible adapter because Ollama's `/v1` endpoint ignored `think:false` and Qwen3 emitted no answer content; see D-068. No prompt, chunking, embedding or retrieval-threshold change was made.

## 4. Preconditions and owner inputs

| Input | Why | Default if unanswered |
|---|---|---|
| One real PDF (digital or scanned) plus the KB it belongs to | X1's only new input | none — X1 cannot start without it |
| Language(s) of the document | OCR language packs and embedding model (`OD-01`) | `OCR_LANGUAGES=eng`, `intfloat/multilingual-e5-small` |
| LLM endpoint/model allowed for the test (`OD-02`) | Real generation | local Ollama `qwen3:8b` per D-033; no cloud egress |
| Whether the PDF may be stored locally and cited in the log | Privacy/retention (`OD-04`) | use a non-sensitive document |
| Docker + Postgres/Redis healthy; Tesseract and Ghostscript installed for scanned PDFs | Pipeline prerequisites | check `/ready` first |

Open decisions `OD-01`, `OD-02` and `OD-08` are **not** resolved by X1. The slice records which provisional values were used and that calibration is still pending.

## 5. Execution steps

1. **Baseline check.** `uv lock --check`, ruff, mypy, `pytest`, `alembic check`; `docker compose ps` healthy; `/health` and `/ready` 200. Record exact output.
2. **Start the stack.** API + one `processing` worker + frontend dev server; confirm the same-origin rewrite (`TRUST_PROXY_HEADERS=true`, `TRUSTED_PROXY_IPS=127.0.0.1,::1`, D-067).
3. **Ingest.** Create/choose the KB, upload the PDF through the admin UI (or inbox scan), and follow the document detail until `INDEXED`. Record the lifecycle timeline, job rows, page count, chunk count and embedding count from the DB.
4. **Verify the active pointer.** Confirm `documents.active_version_id` points at the indexed version and that a reprocess is *not* required. No early `INDEXED` claim without matching counts.
5. **Ask questions.** In `/chat`: one directly answerable question, one multi-hop/paraphrased question, one question whose answer is not in the document. Verify citations resolve to the real document and page, the answer is not empty, the no-evidence case names uncertainty, and the transcript survives a reload.
6. **Eval.** Run `pytest -m eval` and the configured retrieval/answer checks with the real embedding model; record hit@k/MRR/no-answer and the grounded/no-evidence results. If the real model is too slow or unavailable, stop and record it — do not substitute fake vectors and call the slice passed.
7. **Inventory.** Add the row to `docs/LOCAL_SOURCE_INVENTORY.md` and reconcile DB counts against disk.
8. **Cleanup decision.** Keep or remove the test document; if removed, use archive (D-065), never a manual file delete.

## 6. Acceptance criteria

| ID | Criterion | Evidence required |
|---|---|---|
| X1-AC1 | One real PDF reaches `INDEXED` through the real pipeline, with chunk and embedding counts equal | DB query output + document detail screenshot/log |
| X1-AC2 | The indexed version is the active version and no other version is retrievable | `documents.active_version_id` query + retrieval test |
| X1-AC3 | A grounded question returns a streamed answer whose citations are a subset of the retrieved chunks and point at the real document/page | Browser transcript + source rows |
| X1-AC4 | A no-evidence question returns the uncertainty response and makes no LLM call | Transcript + worker/API log showing no generation call |
| X1-AC5 | The transcript persists across reload and belongs to the asking user only | Reload check + second-user 404 check |
| X1-AC6 | Eval output for the real embedding model is recorded with the exact config values | Eval log + `DEVELOPMENT_LOG.md` entry |
| X1-AC7 | The source is recorded in the local inventory and reconciles with DB/disk | Inventory row + SHA-256 check |

If any criterion fails, X1 stops at its gate and the failure is recorded. No criterion may be weakened to pass.

## 7. Evidence bundle (gate note)

`DEVELOPMENT_LOG.md` must contain: slice ID and branch, exact commands, PDF identity (name, SHA-256, pages, digital/scanned), KB and document IDs, lifecycle timeline, chunk/embedding counts, the three questions with answers and citations, eval output, config values used, known issues, and the explicit statement that no MVP/production claim is made.

`TRACEABILITY.md` updates: `FR-ING-01`, `FR-RAG-01…08`, `FR-CHT-01…03`, `AC-01`, `AC-04`, `AC-06`, `AC-14` as the evidence supports them; leave rows partial where the evidence is partial.

## 8. Risks

| Risk | Mitigation |
|---|---|
| Embedding model download fails or is slow on first use | Pre-download into `HF_HOME`; record the delay; do not switch models silently |
| OCR binaries/language packs missing | Check `/ready` and run a scanned fixture first; install packs before the slice |
| Real LLM quality is weak or slow | Record it; tuning is eval-gated follow-up, not an X1 edit |
| Sensitive document text in logs | NFR-PRV-03: log IDs and counts only, never text |
| Real PDF is a near-duplicate of an existing version | Expected behaviour: review queue; resolve through the existing duplicate UI |
| Same-origin rewrite breaks after D-067 | Set `TRUSTED_PROXY_IPS`; the startup warning names the misconfiguration |

## 9. Definition of done for X1

All of §6, the §7 evidence bundle, unchanged green baseline checks, and owner approval at the gate. X1 does not authorize X3 or any other package.

## 10. Execution result (2026-12-08)

**Gate: FAILED at X1-AC4.** Full evidence is in `DEVELOPMENT_LOG.md` (2026-12-08 X1 entry); this table is the AC summary.

| ID | Result | Evidence |
|---|---|---|
| X1-AC1 | PASS | Real 113-page PDF (2,094,700 bytes, SHA-256 `9901c6a9…`) reached `INDEXED`; VALIDATE→INDEX jobs all succeeded; 394 chunks = 394 embeddings; EMBED took 251.66 s and INDEX 0.024 s. |
| X1-AC2 | PASS | `documents.active_version_id = c732aa1c-2efe-493e-a332-eb9f633317f5`; only version 1 exists; every chunk and embedding belongs to that version. |
| X1-AC3 | PARTIAL | API SSE answers streamed with 5 real source snapshots; Q1's 65 % answer is supported by the page-24 table. Q2 cited a page-86 table headed "2-KANAL UPTO 25-KANAL" and Q3 a page-30 industrial-zone table, so their rules are wrong for the requested public-building plot. No browser UI run was performed for this real document. |
| X1-AC4 | **FAIL** | "What is the capital of France?" returned 5 chunks (scores 0.746961–0.743039), 5 citations, `evidence_level=GROUNDED`, and a real LLM answer in 92.57 s. The API log shows 5 Ollama calls for the 4 questions (Q1 answer, Q2 rewrite, Q2 answer, Q3 answer, Q4 answer). The no-evidence short-circuit is unreachable at `RETRIEVAL_MIN_SCORE=0.30`. |
| X1-AC5 | PARTIAL | The Q1/Q2 transcript persisted (4 messages) and an authenticated second user received 404 plus an empty conversation list. No browser reload was run. |
| X1-AC6 | PARTIAL | The repo eval sets are synthetic (hand-authored scores/fake LLM). A one-off real-corpus e5 retrieval eval recorded hit@5 0.80 and MRR 0.70 (one clear miss); no real-corpus answer harness exists. The live answers above are the answer evidence. |
| X1-AC7 | PASS | Inventory row added; content-addressed original hash, DB `file_path`, byte size, page count and counts reconcile. |

No threshold tuning, prompt edit, chunking edit or embedding-model change was made. The next step is an owner decision: fix the no-evidence calibration through the eval-gated process (and decide whether to address the Q2/Q3 evidence-selection quality defect) before X1 can be re-run. X1 does not authorize X3.

### 10.1 Post-run evidence-DB loss (incident, 2026-12-08)

The table above is the historical execution record. At 14:47 local (09:47 UTC), a stray full-suite `uv run pytest` process started without `POSTGRES_DB=rag_test`; the `api` fixture executed `TRUNCATE TABLE ... RESTART IDENTITY CASCADE` against the default `rag` database and committed. The X1 rows (document, version, 394 chunks, 394 embeddings, users, conversations, messages and audit logs) are gone. The original PDF, the 228 extracted artifacts and the external evidence files survive, but no SQL dump, base backup, WAL archive or replication slot exists, so the DB is not recoverable.

Consequences for this gate: AC1/AC2/AC7 were true when observed and remain supported by the `DEVELOPMENT_LOG.md` record, the evidence JSON and the API logs, but they are no longer backed by a live DB. Re-ingestion creates new UUIDs, so the old citation IDs cannot be reproduced. A fresh X1 run after remediation is required for a live-DB gate. D-070 (fail-closed test database) is now urgent and must be implemented before any further test or ingestion run.

## 11. AC4 calibration (2026-12-08, D-071)

D-070 was implemented first: `backend/tests/db_safety.py` makes the test harness fail closed unless `POSTGRES_DB` is explicitly test-only, so no further test run can truncate the development or evidence database.

The no-evidence threshold was then calibrated with real cases, not ad hoc. `backend/tests/eval/test_real_retrieval_eval.py` (opt-in, `REAL_RETRIEVAL_EVAL=1`) replays extract -> normalize -> chunk -> embed in memory on the real 113-page PDF with the real e5 model and measures 12 answerable, 8 no-evidence and 2 diagnostic questions:

| Metric | Value |
|---|---|
| Answerable hit@5 / MRR | 0.833 / 0.736 |
| Highest no-evidence top score | 0.8063 ("What is the boiling point of water?") |
| Lowest answerable relevant score | 0.8487 (fire resistance) |
| Separation band | (0.8063, 0.8487] |
| Feasible thresholds (0.005 sweep) | 0.81 - 0.845 |
| Configured `RETRIEVAL_MIN_SCORE` | **0.83** (midpoint 0.8275 rounded) |

At 0.83 all 8 no-evidence cases return zero chunks (so the answer service short-circuits without an LLM call) and all 12 answerable cases keep at least one relevant chunk. Known limits: a near-domain diagnostic ("maximum building height in New York City") scores 0.8356 and still passes; two answerable cases miss, including "Documents required for commercial building above 48 feet?", which returns pages 19-21 instead of 90-91. Those are retrieval-quality defects, not threshold defects, and are recorded for a later eval-gated fix.

X1 has been re-run after the calibration; the result is in §12.

## 12. Rerun result (2026-12-08/09)

Executed on the real stack (FastAPI + Celery worker + Ollama, e5-small CPU, qwen3:8b, `RETRIEVAL_MIN_SCORE=0.83`). The same 113-page PDF was re-ingested from the immutable original (SHA-256 verified); the live DB now holds document `c72a85e3-1a75-491e-9402-71546ad7fcc2`, KB `Inbox` (`833cf380-7686-4f5a-85d7-fed10e4a1824`) and version `8ffc4393-7750-40f2-891c-fd6e7a7faa05`.

| ID | Result | Evidence |
|---|---|---|
| X1-AC1 | PASS | Real PDF reached `INDEXED` through the real pipeline; VALIDATE 0.065 s, EXTRACT 5.152 s, NORMALIZE 2.125 s, DEDUPE 4.171 s, CHUNK 1.808 s, EMBED 123.428 s, INDEX 0.016 s (OCR PENDING, digital PDF); 394 chunks = 394 embeddings, 113 pages. |
| X1-AC2 | PASS | `documents.active_version_id = 8ffc4393-...`; only version 1 exists; every chunk and embedding belongs to it. |
| X1-AC3 | PASS (mechanics) | The browser transcript for the 1-Kanal public-building question renders the streamed answer ("65 %", page 24) with 10 source chips labelled `Source: lda-building-regulations-2019, page ...`; the cited chunk is one of the retrieved sources. Quality caveat: Q2, Q3 and Q5 selected plausible-looking but non-authoritative tables (recorded below). |
| X1-AC4 | **PASS** | "What is the capital of France?" returned 200 in 0.88 s with `evidence_level=NO_EVIDENCE`, 0 sources, `retrieval_meta.evidence_count=0` and the configured uncertainty text. Ollama's server log has no `/v1/chat/completions` request inside the question window (15:05:55-15:05:56 local), so no LLM call was made. |
| X1-AC5 | PASS | Browser reload: the admin conversation shows the same 2 assistant messages, 5 user messages and 10 source chips before and after reload. Observer login 200; the conversation is absent from the observer's list and `GET` returns 404. |
| X1-AC6 | PASS | Real-corpus eval harness `backend/tests/eval/test_real_retrieval_eval.py` with 20 cases and an exact config snapshot; D-071 records hit@5 0.833 / MRR 0.736 and the calibrated threshold. |
| X1-AC7 | PASS | Inventory §3.2 reconciles the live row: SHA-256 `9901c6a9...`, 2,094,700 bytes, 228 extracted artifacts, no `*.part` left. |

**Known quality defects (not X1 AC criteria, not hidden):** the real-corpus eval misses 2 of 12 answerable cases - the 1-Kanal/30-Marla residential table and the owner-suggested "Documents required for commercial building above 48 feet?" (retrieves pages 19-21 instead of 90-91; the live Q5 answer is correspondingly hedged). A near-domain query ("maximum building height in New York City") scores 0.8356, above the threshold. Three 503 attempts during the rerun persisted user-only messages in the Q1 conversation (5 user vs 2 assistant messages), and one Ollama generation returned 500 before a successful retry; both are recorded rather than hidden.

**Gate status:** all seven ACs pass on the rerun. The gate is submitted for owner approval; no MVP or production-readiness claim is made.
