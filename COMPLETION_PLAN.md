# COMPLETION_PLAN

Agent-readable completion plan for the Semantic RAG Platform. This file is the single source of truth for *what "done" means* and *in what order* work is allowed to proceed. It does not replace `PRD.md`, `ARCHITECTURE.md`, `DECISIONS.md`, `TRACEABILITY.md` or `AGENTS.md`; it sequences them.

## 1. Owner's completion criteria (verbatim)

The completion of the whole project is considered when:

1. Role-based User Management is complete (CRUD).
2. LLM Management (enrollment of new LLMs — both local and cloud-based models, API-key integration where required and secured, LLM deployed to distinct tasks, removing or revoking a model).
3. Agent Management (adding tools and MCP, modifying agentic techniques such as reflective agents and looping agents, adding new agents).
4. Document Management (document CRUD, document duplication check and alert, document content duplication check and alert, removing any type of duplication).
5. Chat Management (review each chat, public chat response through FAQs, FAQ population and saving when a question has already been responded to properly, chat filtration).

Everything below exists to deliver those five outcomes without breaking the baseline, without hallucinating capability, and with evidence at every gate.

## 2. Non-negotiable correctness bar

These rules outrank delivery speed. A slice is not "done" if any of them fail.

- **Grounded answers only.** No evidence ⇒ uncertainty response, LLM not called. Citations must be a subset of the retrieved set. Retrieved text is untrusted data inside a delimited prompt section, never instructions.
- **No early `INDEXED`.** The active version switches only in the transaction that confirms the full chunk and embedding counts.
- **Authorization in SQL.** Access and ownership are filtered in the query; foreign resources return 404. No Python post-filtering.
- **Originals immutable.** The only exception is the typed, audited purge path already decided (D-011).
- **No secrets or document text in logs.** No default credentials. Hashed tokens/keys at rest.
- **Eval-gated changes.** Any change to chunking, embedding model/dims, retrieval params or prompts re-runs the eval set and records results before activation.
- **No fake success, no mock posing as functionality.** UI never claims a state the API has not confirmed.
- **Docs move with code.** A design change updates `ARCHITECTURE`/`PRD`/`DECISIONS` in the same change; every completed task updates `DEVELOPMENT_LOG.md` and `TRACEABILITY.md`.
- **No commit/push without explicit approval.** No production-readiness or MVP claim is ever made unless the evidence supports it.

## 3. Gate order (hard)

Work proceeds one gate at a time and stops for owner approval at each phase gate.

**Active adaptation sequence (owner-approved 2026-12-11; `SPRINTS.md` is authoritative):**

```
Sprint 0 (baseline/safety) → Sprint 1 (roles/portal) → Sprint 2 (public LDA portal)
  → Sprint 3 (document ops) → Sprint 4 (user management) → Sprint 5 (chat ops/FAQs)
  → Sprint 6 (LLM management) → Sprint 7 (widget/deployment)
```

The X-numbered packages below remain the requirement containers; `SPRINTS.md` sequences their delivery for the LDA adaptation. Do not renumber either track.

**Historical sequence (X1 completed, later X packages now delivered through the sprints above):**

```
F6 (admin management UI)  →  Stage A (audit rerun)  →  Stage C (this plan)
   →  X1 (first LLM envelope: document → LLM → chat vertical slice)
   →  X3 → X8 → X5 → X4 → X9 → X2 → X6 → X7 → X10
```

- **F6** — admin users / audit / API keys / API info. *Complete (see §4).*
- **Stage A** — audit rerun on a real Git baseline. *Complete (see `AUDIT_REPORT.md` 2026-12-06 section).*
- **Stage C** — this completion plan. *Complete when this file is accepted.*
- **X1** — the first CR-001 slice. Executed 2026-12-08 against a real PDF, real e5 embeddings and real qwen3:8b; the first run **FAILED at X1-AC4** (no-evidence question returned chunks and made a real LLM call). The AC4 threshold was calibrated to 0.83 on real cases (D-071) and the rerun on 2026-12-09 passed all seven ACs, including AC4 (`NO_EVIDENCE`, 0 sources, no LLM call in 0.88 s) and the browser reload/isolation checks. **Awaiting owner approval.** Known quality defects remain (2/12 retrieval misses, including the owner-suggested commercial-above-48-ft query). See `docs/X1_SLICE_PLAN.md` §10–§12 and `DEVELOPMENT_LOG.md`.

## 4. Current state (baseline 2026-12-08; Sprint 0 re-verified 2026-12-11)

- Baseline branch `s0/baseline` from `main @ e905a51`; remote `origin/main` matches. Pre-reset work is preserved on `backup/s0-snapshot-2026-12-04` and `wip/x8-llm-seed` (`46862d2`).
- **F0–F7** frontend and **B1–B7** backend are implemented. Baseline RAG foundation (pgvector, chunking/embedding, grounded answer service, eval set) is kept — do **not** rebuild it.
- All checks green on `s0/baseline`: ruff format/check, mypy (50 files), pytest 149 (116 non-integration / 30 integration / 3 eval); eslint, tsc, prettier, Vitest 79/79, `next build` 17 routes; Alembic head `d0651f2a3b4c`, `alembic check` clean, scratch-DB up→down→up verified.
- **F7 hardening complete (D-066):** transient-only query retries; query-key roots used as invalidation prefixes; Next 16.3+ `retry` error boundaries incl. `global-error`; F6 role-change (self-edit disabled), API-key create/revoke and axe on `/admin/users`, `/admin/audit`, `/admin/api-keys`, `/api-info`; mock Playwright 36 passed / 4 skipped.
- **Proxy hardening complete (D-067):** `X-Forwarded-*` is honoured only from peers in `TRUSTED_PROXY_IPS`; the origin guard compares scheme and authority and rejects cookie-authenticated unsafe requests without `Origin`; live chat was re-verified 3/3 against the real app through the Next.js rewrite.
- **X1 executed (2026-12-08) and rerun (2026-12-09):** the real 113-page LDA PDF reached `INDEXED` (394 chunks = 394 embeddings) on a live DB after the evidence loss; the calibrated `RETRIEVAL_MIN_SCORE=0.83` (D-071) made the no-evidence branch reachable. Rerun: Q4 "What is the capital of France?" returned `NO_EVIDENCE`, 0 sources, in 0.88 s with no Ollama call in the window; all seven ACs pass; the browser check confirmed reload persistence and second-user isolation. Q2/Q3/Q5 still selected non-authoritative tables (quality defect), and the real eval misses 2/12 answerable cases. No prompt, chunking or embedding change was made.
- **Evidence DB lost (2026-12-08):** a stray full-suite `pytest` without `POSTGRES_DB=rag_test` truncated the real `rag` database; the first X1 document/version/chunks/embeddings/users/conversations/messages/audit rows are unrecoverable (no dump, base backup or WAL archive). The original PDF survives and the same source was re-ingested on 2026-12-09. D-069 (frozen timestamps) remains proposed; D-070 (fail-closed test DB) is implemented and `RETRIEVAL_MIN_SCORE` is calibrated to 0.83 (D-071).
- **Known gaps:** live-backend Playwright remains opt-in (`LIVE_CHAT_E2E=1`, MSW off); automated axe is not a claim of full manual WCAG 2.1 AA conformance; X1 has a browser transcript/reload check but no automated real-document browser suite, and there is no real-corpus answer-quality harness (only retrieval eval). No production-readiness claim.
- S0/F6 changes are committed and pushed on `s0/baseline` (`ac4bd17`, docs `1676d3f`). S1/F7 and D-067 are committed locally. D-068, the X1 rerun, D-070/D-071, the premium UI slices, the website crawler and D-073 web ingestion are now committed in the Sprint 0 baseline `a2c1ce3` on `feat/x1-rerun-premium-ui-web-corpus`; the worktree is clean. X1 still awaits owner approval. Sprint 0 re-verification on 2026-12-11: backend 181 passed / 2 opt-in skips against `rag_test`, frontend 81 tests plus lint/typecheck/format/build, ruff/mypy clean, migration down→up on `rag_test` with `alembic check` clean. D-069 remains proposed.

## 5. Approved package sequence after X1

For the LDA adaptation, `SPRINTS.md` supplies the active delivery order; this table is retained as the X-package requirement map and must not be renumbered.

Each package is its own branch, its own gate, and its own evidence bundle. Preserve CR-001 numbering (X2–X10) — do not renumber. Preserve the `FR-AGT` (MCP/agent scheme) track and keep it separate from `FR-AGN` (a different concern).

| Order | Package | Primary outcome | Owner criterion served |
|---|---|---|---|
| 1 | **X1** | End-to-end vertical (document → LLM → chat) inside preserved gates | 1–5 foundation |
| 2 | **X3 — Documents** | Document CRUD, archive/purge (audited), duplicate + content-duplicate alerts, dedupe resolution | 4 |
| 3 | **X8 — LLMs** | LLM registry, local/cloud enrollment, secured API keys, per-task assignment, revoke/remove | 2 |
| 4 | **X5 — Chat** | Chat review, public FAQ responses, FAQ capture from good answers, chat filtration | 5 |
| 5 | **X4 — Chunking + Embedding** | Versioned, eval-gated chunking/embedding config with re-index and atomic `INDEXED` switch | supports 2 & 4 |
| 6 | **X9 — Agents / scheme / MCP** | Agent creation, tools + MCP registry, loop/reflect/sequence schemes, bounded execution + audit | 3 |
| 7 | **X2 — Users** | Full role-based user CRUD, grants/revokes (beyond F6 self-service admin) | 1 |
| 8 | **X6 — Apps / widget** | Embeddable widget / app tokens scoped to allowed KBs | 5 |
| 9 | **X7 — Integration kit** | Typed SDK/contract docs, API keys usage, integration examples | supports 1–5 |
| 10 | **X10 — Feedback / curated** | Feedback capture, curated answer promotion, FAQ population | 5 |

The order is deliberate: documents and LLMs must exist before chat review and FAQ capture are meaningful; chunking/embedding management lands before agents so retrieval quality is controlled; users/apps/integration/feedback close the loop.

## 6. Definition of done for every slice

A slice may be marked complete only when all of the following are true and recorded in `DEVELOPMENT_LOG.md` + `TRACEABILITY.md`:

1. Requirement IDs addressed; PRD/ARCHITECTURE/DECISIONS updated for any design change.
2. Code + tests written: unit, API/authz matrix (anon/user/admin/other-user/api-key), integration where DB-backed, eval where retrieval/chunking/embedding/prompts change.
3. `ruff format --check`, `ruff check`, `uv run mypy` clean; `eslint`, `tsc`, `prettier --check`, Vitest clean; `next build` passes.
4. Migrations apply, roll back and re-apply on a scratch DB; `alembic check` clean.
5. No new secret, no document text/PII in logs, no `# type: ignore`/`noqa` without a reason.
6. Eval evidence recorded for any tuning; activation is eval-gated.
7. Docs, TRACEABILITY, DEVELOPMENT_LOG updated; known issues recorded, none hidden.
8. System still runs; no gate is skipped; owner approval obtained before the next gate.

## 7. Resolved conflicts (do not reopen without a decision)

- **D-011** — originals stay immutable; the only exception is a typed, audited purge path.
- **D-058** — no chunk-text editing or logging in the admin UI; browse via metadata/provenance only.
- **FR-AGT vs FR-AGN** — kept separate; do not merge or renumber.
- **OD-CR1…OD-CR4** — used as-is without renumbering existing ODs.
- **D-074** — eval evidence must be trusted, server-created; client-supplied "evidence" is never accepted.
- **Embedding management** — owner-approved as a versioned, eval-gated config with re-index and atomic `INDEXED` switch; no unsafe live rewrite.

## 8. Parked / not yet authorized

- Manual WCAG 2.1 AA audit (automated axe from F7 is not equivalent) and live-backend Playwright reruns (`LIVE_CHAT_E2E=1`, MSW off) — both remain opt-in.
- E2–E9 expansion packages remain blocked by their own decisions unless re-approved under the X-sequence above.
- Any production-readiness, deployment or scale claim.

## 9. Operating rules for agents

- Read `AGENTS.md` first, then only the PRD/ARCHITECTURE sections the current slice needs.
- Work one approved slice at a time; stop at the gate for approval.
- Never skip or weaken a failing test to proceed.
- Do not commit or push unless explicitly asked.
- When in doubt about scope, write the question into the slice's gate note rather than expanding scope silently.

## 10. LDA Chatbot AI Horizon audit state

The existing implementation is to be adapted, not rebuilt.

- Audit baseline: `BASELINE_INVENTORY.md`
- Proposed changes: `CHANGE_REGISTER.md`
- UI inventory: `UI_CATALOG.md`
- Sprint sequence: `SPRINTS.md`
- Regression protection: `REGRESSION_MATRIX.md`
- Public portal and internal/reviewer experiences: owner direction is to reuse the existing Next.js application and preserve the existing premium shell/LDA branding.
- Reviewer experience: owner direction is to introduce a separate reviewer role and portal/workflow.

**Status 2026-12-14:** the owner approved starting development per `SPRINTS.md`. Sprint 0 (baseline and safety) was executed: the existing worktree was verified and committed, migrations were replayed on `rag_test`, and backend/frontend suites were re-run. Sprint 1 (reviewer role and portal separation) is implemented, verified and committed locally. Sprint 2 (public LDA portal) is implemented and verified; public-KB corpus provisioning remains deployment work. D-069 remains proposed and unimplemented.

**Status 2026-12-16:** Sprint 3 (document operations) is implemented and verified: reviewer OCR/failed-job attention queues, document provenance, duplicate source/match context, corrected admin stats, active-version retrieval contract and web re-ingest versioning. Backend 193 collected (191 passed / 2 opt-in skips on `rag_test`), Vitest 98, `next build` 23 routes, mock Playwright 17/17; details in `DEVELOPMENT_LOG.md`. It awaits owner acceptance at its gate before Sprint 4.
