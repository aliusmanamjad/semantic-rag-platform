# X1 — First vertical slice (proposed)

v0.1 · 2026-12-07 · Status: **Proposed; no implementation is authorized until the owner approves this slice.**

This file scopes `X1` from `COMPLETION_PLAN.md` §3–§5. It is a plan, not evidence: nothing here claims that a real document, a real embedding model or a real LLM has been exercised yet.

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
