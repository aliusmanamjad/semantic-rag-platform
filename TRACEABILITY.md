# TRACEABILITY
Requirement → phase → status → code → tests. Update on every completed task. Status: ☐ planned · ◐ in progress · ☑ done (tests green).

| ID | Pri | Phase | Status | Implementation | Tests |
|---|---|---|---|---|---|
| FR-KB-01 | M | 6 | ☑ | UI CRUD + access badges (F5) and backend CRUD/SQL-level visibility (B2) complete; KB names/counts link to `/admin/documents?kb_id=<id>` with the KB filter preselected (D-081); deleting a KB cascades through documents, versions, chunks and `chunk_embeddings` via DB `ON DELETE CASCADE` | Vitest KB schema, `knowledge-base-table.test.tsx`, `document-manager.test.tsx`; Playwright KB CRUD and KB-to-documents click-through; API `test_kb_crud_requires_admin`, `test_deleting_kb_deletes_its_embeddings_only` |
| FR-ADM-01 | M | 8 | ☑ | UI stats/recent activity (F5) and backend `/admin/stats` aggregates (B2) complete; Sprint 3 corrects indexed/OCR/duplicate/failed counts to non-archived current state | Playwright mock dashboard; API `test_admin_stats_users_and_audit_logs` |
| FR-ADM-02 | M | 8 | ☑ | Backend user list/role change/deactivate (B2) and F6 admin users UI (self-edit blocked, role/status dialog, pagination) | API `test_admin_stats_users_and_audit_logs`; Vitest `user-table.test.tsx`, `users/schemas.test.ts`; Playwright F7 role change plus disabled self-edit and axe |
| FR-ADM-03 | M | 8 | ☑ | Backend append-only audit log endpoint (B2) with SQL `action`/`target` filters and F6 audit table + filter form | API `test_admin_stats_users_and_audit_logs` (filtered and empty); Vitest `audit-log-table.test.tsx`, `schemas.test.ts` |
| NFR-REL-01 | M | 3 | ☑ | CAS/idempotent resumable steps and per-step retry (B2–B4), atomic chunk replacement (B5), resumable batched embedding upserts and atomic `INDEXED` after verified counts (B6) | Unit lifecycle tests; B3/B4/B5 retry integration tests; `test_partial_embedding_batches_are_resumed_on_retry`; `test_index_refuses_mismatched_counts_and_retry_recovers` |
| NFR-OPS-01 | M | 1 | ☑ | B1 JSON logging + request IDs; `/health` and `/ready` (DB, Redis, dim, LLM) | unit error tests; API health/ready tests; integration readiness tests; HTTP smoke |
| NFR-OPS-02 | M | 1 | ◐ | B1 single env-driven `Settings`, no literals; Compose still needs backend/worker services | config unit tests; `.env.example` key review |
| NFR-MNT-01 | M | 1 | ☑ | frontend lint/typecheck/format clean (F0–F5); B1 ruff + mypy strict (`rag`) clean; Alembic-only schema changes | frontend scripts; backend ruff/mypy; `alembic check` |
| NFR-TST-01 | M | 9 | ☐ | | |
| NFR-TST-02 | M | 9 | ☐ | | |
| NFR-PRF-01 | OPEN (OD-07) | 9 | ☐ | | |
| FR-ING-01 | M | 3 | ☑ | UI drag-drop upload/validation (F5) and backend upload → INDEXED processing (B2–B6); X1 ran a real 113-page PDF through the full pipeline on 2026-12-08 (394 chunks = 394 embeddings) | Vitest upload schema/mutations; Playwright upload processing state; API/B3/B4/B5 upload and pipeline tests; B6 indexing integration tests; X1 live run (DB rows later lost in the 2026-12-08 incident) |
| FR-ING-02 | M | 3 | ☑ | Admin-triggered `/api/v1/documents/inbox-scan` (B2) and F5 UI trigger; scheduled scan remains planned | API `test_inbox_scan_only_enqueues_stable_pdfs`; Playwright admin inbox-scan |
| FR-ING-03 | M | 3 | ☑ | `*.part` staging, age guard and atomic `os.replace` complete (B2) | API `test_inbox_scan_only_enqueues_stable_pdfs`; unit file-store test |
| FR-ING-04 | M | 3 | ☑ | Extension/`%PDF-`/size/page-count/encryption/corruption validation and SHA-256 (B2–B3) | Unit upload-validation test; B3 corrupt/encrypted fixture tests |
| FR-ING-05 | M | 3 | ☑ | Content-addressed immutable originals (B2, D-037) | Unit file-store test; originals untouched in B4 fixtures |
| FR-ING-06 | M | 3 | ☑ | 15-state lifecycle, CAS steps, per-step retry, stored errors (B2–B4) | Unit `test_lifecycle_transitions_and_retry`; B3/B4 retry integration tests |
| FR-ING-07 | M | 3 | ☑ | Reprocess creates a new immutable version (B2) | API `test_reprocess_creates_new_version` |
| FR-ING-08 | M | 3 | ☑ | UI status/jobs/errors/extraction detail (F5) plus B3 per-page extraction/OCR records and text artifacts; Sprint 3 adds document provenance (web/upload, source URL, SHA-256, discovered time) and an OCR-attention summary to the detail view | Playwright document detail; API documents tests; API `test_document_detail_reports_provenance_and_duplicate_context`; Vitest `source-provenance.test.tsx`/`ocr-attention-card.test.tsx`; B3 integration tests |
| FR-EXT-01 | M | 4 | ☑ | `PyMuPdfExtractor` reads native text per page with `sort=True`; page numbers preserved through normalization (D-040) | Unit classification tests on digital/mixed fixtures; integration page assertions |
| FR-EXT-02 | M | 4 | ☑ | Configurable min chars, replacement-char ratio, alnum ratio and image coverage; `NATIVE`/`OCR_REQUIRED`/`UNCERTAIN` (D-039) | Unit threshold tests; OCR-disabled test; corrupt/encrypted rejection tests |
| FR-OCR-01 | M | 4 | ☑ | `OcrEngine` port; OCRmyPDF+Tesseract builds a subset of only flagged pages (D-040) | Mixed-PDF integration asserts OCR called for page 2 only; real OCR smoke on scanned fixture |
| FR-OCR-02 | M | 4 | ☑ | Separate `ocr/<version>/` artifacts; engine, version, language, timestamp and warnings stored (migration `b612296c8fb0`) | Integration provenance assertions; `alembic check` |
| FR-NRM-01 | M | 4 | ◐ | Deterministic NFC/whitespace/hyphen normalization with page markers, title/filename/method and OCR metadata in `metadata.json`; heading/table structure detection deferred | Unit determinism/canonical-text test; integration canonical text assertions |
| FR-DUP-01 | M | 5 | ☑ | Intake SHA-256 (B2) compared against other same-KB versions in the `DEDUPE` step; L1 candidates at score 1.0 (D-042/D-043) | B4 integration `test_identical_file_produces_l1_candidate`; KB-isolation test |
| FR-DUP-02 | M | 5 | ☑ | Case-folded, whitespace-collapsed canonical-text SHA-256 stored in `text_sha256`; different bytes with identical text produce L2 | Unit fingerprint invariance test; `test_renamed_bytes_produce_l2_candidate` |
| FR-DUP-03 | M | 5 | ☑ | Deterministic 5-word-shingle MinHash and configurable Jaccard threshold; strongest level wins per matched version | Unit threshold/near/topic tests; `test_near_duplicate_produces_l3_candidate`; `test_same_topic_different_document_is_approved` |
| FR-DUP-04 | M | 5 | ☑ | Any hit → `REVIEW_REQUIRED`; all decisions settled → `APPROVED` only on a clean sweep, else `REJECTED`; no silent overwrite (D-043) | F5 Playwright decision flow; B4 decision integration tests; API append-only decision test |
| FR-DUP-05 | M | 5 | ☑ | Candidates and append-only decisions with audit events; no per-decision history endpoint in contract (D-030). Sprint 3 adds source/matched document IDs and source URLs to the candidate read and links them from the decision table | B4 decision test asserts two distinct recorded outcomes and 409 on replay; API audit-log test; `test_document_detail_reports_provenance_and_duplicate_context` |
| FR-RAG-01 | M | 6 | ☑ | Configurable recursive page-aware splitter with size/overlap/separators, contiguous `seq`, exact page ranges and persisted embedding model ID (B5/B6, D-044/D-046) | Unit chunking tests; three-case deterministic chunking eval; B4/B5 integration retry/review tests; `test_embed_and_index_activate_version` |
| FR-RAG-02 | M | 6 | ☑ | Provider-independent batched embeddings, transient retry, failed-batch resume, model/dim validation and no mixed models per version (B6, D-045/D-046) | `test_b6_embedding.py`, `test_b6_embedding_provider.py`, `test_partial_embedding_batches_are_resumed_on_retry` |
| FR-RAG-03 | M | 6 | ☑ | pgvector cosine/HNSW storage with chunk/version/document IDs in the existing schema; no migration (B6) | `test_embed_and_index_activate_version`; B6 retrieval integration tests; `alembic check` |
| FR-RAG-04 | M | 6 | ☑ | Top-k, `RETRIEVAL_MIN_SCORE`, `HNSW_EF_SEARCH` and SQL KB/document/access/status filters (B6); X1 real-corpus e5 eval recorded hit@5 0.80 / MRR 0.70 (5 answerable, one miss); `RETRIEVAL_MIN_SCORE` calibrated to 0.83 on a 20-case real-corpus eval (band 0.8063-0.8487, hit@5 0.833, MRR 0.736; D-071) | `test_b6_retrieval.py` unit/integration; `tests/eval/test_retrieval_eval.py`; `tests/eval/test_real_retrieval_eval.py` (opt-in); X1 rerun pending |
| FR-RAG-05 | M | 6 | ☑ | Only the active `INDEXED` version is searchable; reprocess keeps the old pointer until the new version is indexed (B6). Sprint 3 tightened the SQL filter to the active version's status only, so a newer version in review cannot hide already-indexed content | `test_only_active_indexed_versions_are_retrievable`; `test_active_indexed_version_survives_newer_review_state`; `complete_index` count guard |
| FR-RAG-06 | M | 7 | ☑ | Versioned prompt files, grounded LLM answer and configured uncertainty text; no LLM call when retrieval returns no evidence (D-048). The original X1 no-evidence question returned 5 chunks at 0.30 and made a real LLM call (AC4 FAIL); after the 0.83 calibration (D-071) the 2026-12-09 rerun returned `NO_EVIDENCE` with 0 sources in 0.88 s and no LLM call | `test_no_evidence_never_calls_llm`; B7 answer eval `no-evidence`; retrieval eval no-answer case; `tests/eval/test_real_retrieval_eval.py`; X1 rerun in `DEVELOPMENT_LOG.md` |
| FR-RAG-07 | M | 7 | ☑ | `RagAnswer` with answer, source snapshots (document/page/chunk/score), retrieval metadata, evidence level and grounding-derived confidence (`HIGH`/`MEDIUM`/`LOW`); mapped to the OpenAPI schema and rendered as a color-coded badge (D-082); X1 live SSE returned 5 real sources and `GROUNDED` for all four questions | B7 answer/API tests assert `GROUNDED`, `confidence`, sources and persisted snapshots; `test_public_chat_reports_medium_confidence_for_partial_grounding`; eval `expected_confidence`; Vitest `message-bubble.test.tsx`, `stream.test.ts`; X1 live run. Note: valid citations do not guarantee answer correctness (Q2/Q3 cited the wrong tables) |
| FR-RAG-08 | M | 7 | ☑ | Evidence is untrusted data in a delimited prompt section; invented citations are stripped and the answer becomes `UNCERTAIN` (D-048) | `test_invalid_citation_is_removed_and_answer_is_uncertain`; answer eval `injection-in-evidence` and `invalid-citation` |
| FR-RAG-09 | M | 7 | ☑ | Framework-free `LlmProvider` port with one config-driven OpenAI-compatible streaming adapter; retries happen only before the first token (D-017/D-033/D-049) | `test_b7_llm_provider.py`; adapter status/error tests |
| FR-RAG-10 | S | 7 | ☑ | Config-gated standalone-question rewrite feeds both retrieval and generation; history is a separate trusted prompt section | `test_followup_rewrite_uses_history`; answer eval `followup-rewrite` |
| FR-RAG-11 | F | 6 | ☐ | | |
| FR-CHT-01 | M | 7 | ☑ | Owner-scoped create/list/get/rename/delete with SQL ownership filter and 404 for foreign resources (D-050); X1 live second-user login returned 404 for the admin conversation and an empty list | `test_conversation_is_owner_scoped`; 29-path contract test; X1 live isolation check (DB rows later lost in the 2026-12-08 incident) |
| FR-CHT-02 | M | 7 | ☑ | User and assistant messages persist with monotonic timestamps, lowercase wire statuses and JSONB source snapshots; X1 live Q1/Q2 conversation persisted 4 messages | `test_rag_chat_streams_grounded_answer_and_persists_messages`; disconnect/error tests; X1 live persistence check (DB rows later lost in the 2026-12-08 incident) |
| FR-CHT-03 | M | 7 | ☑ | SSE `token`/`sources`/`done`/`error` frames with error and disconnect statuses persisted honestly (D-028/D-050); X1 live SSE streamed `token`/`sources`/`done` for all four questions | SSE frame assertions; `test_llm_failure_streams_error_and_incomplete_message`; disconnect test; X1 live SSE evidence (DB rows later lost in the 2026-12-08 incident) |
| FR-CHT-04 | M | 7 | ☑ | Config-gated hashed `pubsid`, Redis rate limit, public-KB-only SQL filter and process-local session transcript (D-027/D-029/D-050); `/public` landing + `/public/privacy` + suggested questions (D-079); streamed public answers show each response's confidence level as a color-coded `Confidence: High/Medium/Low` badge beside the evidence badge (D-082) | public session/gate/isolation tests; `test_public_chat_reports_medium_confidence_for_partial_grounding`; Playwright `public-portal.spec.ts` (4/4 incl. responsive axe) and `public-chat.spec.ts` (confidence label); Vitest `message-bubble.test.tsx`; rate-limit check on session and chat |
| FR-CHT-05 | M | 7 | ☑ | UI consumes `/api/v1` only; no retrieval logic in frontend | API facade review; Vitest/Playwright |
| FR-AUTH-01 | M | 2 | ☑ | UI complete (F3); backend register/login/logout/`me` with httpOnly cookies complete (B2) | Playwright auth validation/login/logout; Vitest auth schemas/errors/redirect; API auth tests |
| FR-AUTH-02 | M | 2 | ☑ | argon2id `PasswordManager` with configurable cost and minimum length (B2) | Unit password hashing test |
| FR-AUTH-03 | M | 2 | ☑ | Access JWT + hashed opaque refresh, family revocation on logout (B2); D-036 adds rate-limited `/auth/refresh` rotation in one family, row-locked reuse detection with family revocation, and browser 401 retry without reading cookies | API `test_refresh_rotates_tokens_in_one_family`, `test_refresh_reuse_revokes_entire_family`, `test_refresh_requires_cookie`, `test_refresh_is_rate_limited`, `test_cross_origin_refresh_is_rejected`; Vitest `client.test.ts` retry/no-retry cases and `stream.test.ts` unauthorized stream retry; Playwright mock expiry recovery |
| FR-AUTH-04 | M | 2 | ☑ | `require_admin` (management), `require_reviewer`/`ReviewerDep` (admin+reviewer) and SQL-level KB visibility; reviewer reads/decisions/reprocess/retry allowed, management denied; 404 for foreign resources (B2, D-078) | API authz matrix (anon/user/admin/reviewer); `test_reviewer.py` deny matrix and role assignment |
| FR-AUTH-05 | M | 2 | ☑ | CLI `create-admin` prompts; registration grants only `user`; no default credentials (B2) | CLI smoke; API role assertion |
| FR-AUTH-06 | M | 2 | ☑ | Redis fixed-window limiter on auth routes, fails closed (B2); limiter identity uses the direct peer unless the proxy is allow-listed (D-067) | API rate-limit test; unit limiter test; `test_proxy.py::test_client_ip_honours_forwarded_only_when_trusted` |
| FR-AUTH-07 | F | 2 | ☐ | Future scope (email verification/reset/MFA/SSO) | — |
| FR-API-01 | M | 7 | ☑ | Versioned `/api/v1`, provisional OpenAPI, uniform error body and public/admin separation (B1–B2/B7) | API tests; `test_b7_contract_paths_are_registered` (31 paths); unit error tests |
| FR-API-02 | M | 7 | ☑ | Admin-only key issuance with one-time display, SHA-256 storage, KB grants and `X-API-Key` principal on `/rag/chat` (D-013/D-050); F6 API-keys UI creates/revokes with one-time key card and KB labels | `test_api_client_key_is_scoped_and_revocable`; API-key authz by revocation; Vitest `api-key-table.test.tsx`, `schemas.test.ts`; Playwright F7 create (one-time key) and revoke with list invalidation + axe |
| FR-API-03 | S | 7 | ☑ | F6 `/api-info` page documents base URL, `X-API-Key` auth, OpenAPI JSON link and `/docs` availability; generated OpenAPI is linked by README | Frontend `next build` route list includes `/api-info`; `typecheck`/`lint` green |
| NFR-PRV-01 | M | 7 | ☐ | Retention values remain pending OD-04; public-session TTL is config-driven | — |
| NFR-PRV-02 | M | 7 | ☑ | Conversation delete cascades messages and is owner-scoped | `test_conversation_is_owner_scoped` |
| NFR-PRV-03 | M | 7 | ☑ | No doc text, prompts, API keys or session tokens in logs; LLM adapter logs status only | Code review; adapter test asserts no content logging |
| NFR-PRV-04 | M | 7 | ☑ | README warns that cloud LLM config sends retrieved text off-premises; F6 `/api-info` repeats the provider privacy notice; `/public/privacy` discloses session-memory handling, public-only retrieval and the cloud/on-premises model provider path (D-079) | README setup note; `/api-info` page; Playwright `public-portal.spec.ts` privacy assertions and axe |
| NFR-SEC-01 | M | 2 | ☑ | B2 routes, B6 retrieval and B7 chat all authorize server-side; user, public-session and API-client KB visibility is filtered in SQL with 404 for foreign resources | API authz matrices; public isolation test; API-key grant test |
| NFR-SEC-02 | M | 2 | ☑ | Pydantic boundaries, upload byte cap, sanitized names, `*.part` staging and SHA-256 content-addressed storage (B2) | API upload validation test; unit file-store test |
| NFR-SEC-03 | M | 2 | ☑ | Redis fixed-window limits on auth (B2), public session/chat and `/rag/chat` API-key/cookie routes (B7) | `test_auth_rate_limit`; public-session rate-limit config review; API chat limiter in `rag_context` |
| NFR-SEC-04 | M | 2 | ☑ | CORS allow-list, env-only secrets, router-level same-origin guard on unsafe requests, security headers on all responses (B2) and trusted-peer-only `X-Forwarded-*` handling with scheme+authority matching and missing-`Origin` rejection for cookie auth (D-067) | API cross-origin + security-header tests; `test_cookie_authenticated_request_without_origin_is_rejected`; `test_proxy.py` unit cases; `test_live_chat_origin.py` (6 cases) |
| FR-UI-01 | M | 8 | ☑ | F0–F7 delivered login, register, admin dashboard, KB/document library, upload monitor, duplicate review, document details, dashboard, chat, public chat, user management, audit log, API keys and API info; reviewer portal (D-078); public LDA landing and privacy notice (D-079); topbar role-aware shortcuts | Playwright `auth.spec.ts` and existing flows; `reviewer.spec.ts` 3/3; `public-portal.spec.ts` 4/4; F6 role-change/API-key specs and axe on `/admin/users`, `/admin/audit`, `/admin/api-keys`, `/api-info` (F7); Vitest `session-status.test.tsx`, `public-portal.test.tsx` plus table/schema tests |
| FR-UI-02 | M | 8 | ☑ | UI truthful processing status (F5); backend CAS transitions through `INDEXED` (B2–B6) | Vitest status mapping; Playwright upload/detail flows; B3/B4/B5 integration tests; B6 indexing integration tests |
| FR-UI-03 | M | 8 | ☑ | UI complete (F4): sidebar, rename/delete, citations, copy, streaming, empty/loading/error states; global and route error boundaries use Next 16 `retry` (F7, D-066); B7 SSE/persistence and D-052 mock-off live chat verified | Vitest `stream.test.ts` wire events/abort, `message-bubble.test.tsx` citations/copy/incomplete, `composer.test.tsx`, `schemas.test.ts`; Playwright `chat.spec.ts` mock stream/error/stop + axe; live `live-chat.spec.ts` authenticated stream/citations/persistence, real SSE error and public isolation (3/3); API `test_rag_chat_streams_grounded_answer_and_persists_messages`, `test_llm_failure_streams_error_and_incomplete_message`, `test_disconnect_persists_incomplete_assistant_message` |
| FR-UI-04 | S | 8 | ☑ | tokens + `next-themes` + theme toggle (F2); F7 axe pass on core and admin flows | Playwright axe on `/`, `/design-system`, admin, chat, public chat and management pages |
| FR-UI-05 | S | 8 | ◐ | token contrast, labelled forms and shell (F2/F3); F7 automated axe pass on core flows; no manual WCAG 2.1 AA audit was performed | Playwright axe + responsive checks + RTL states |

| AC | Verified by | Status |
|---|---|---|
| AC-01 | X1 real 113-page PDF reached `INDEXED` with 394 chunks = 394 embeddings, VALIDATE→INDEX all succeeded and `documents.active_version_id` was set. The 2026-12-08 evidence DB rows were destroyed by the truncation incident, but the 2026-12-09 rerun re-ingested the same immutable original into a live DB (document `c72a85e3-...`, version `8ffc4393-...`, 394 = 394, active version set) | ☑ |
| AC-02 | Scanned fixture classified `OCR_REQUIRED`, OCR output mapped back to page 1 and retrievable in canonical text | ☑ |
| AC-03 | Mixed fixture integration test asserts exactly page 2 is sent to OCR | ☑ |
| AC-04 | | ☐ |
| AC-05 | B4 unit + integration tests: identical → L1, renamed bytes → L2, edited paragraph → L3, same-topic → no candidate; originals never overwritten | ☑ |
| AC-06 | | ☐ |
| AC-07 | B7 API/eval tests assert source document/page/chunk citations from `INDEXED` docs and uncertainty with no evidence. X1 real answers cited real pages, but Q2/Q3 cited the wrong tables and the no-evidence question originally returned `GROUNDED` with 5 citations plus a real LLM call (X1-AC4 FAIL). After the 0.83 calibration (D-071), the 2026-12-09 rerun returned `NO_EVIDENCE` with 0 sources in 0.88 s and made no LLM call (Ollama server log), so AC4 passes. Q2/Q3/Q5 still selected non-authoritative tables (answer-quality defect, not citation validity) | ☑ |
| AC-08 | Answer eval `injection-in-evidence` asserts chunk text is inside the delimited evidence section and cannot alter trusted instructions | ☑ |
| AC-09 | `test_public_chat_uses_public_kb_only` proves a private KB chunk is not a public source; `test_public_chat_short_circuits_without_public_evidence` proves a private-only corpus yields `NO_EVIDENCE` with no sources and no model call; live `public chat streams a citation and isolates sessions` proves a second browser session has no transcript | ☑ |
| AC-10 | `test_conversation_is_owner_scoped` asserts 404 for foreign get/messages/delete | ☑ |
| AC-11 | API authz tests assert 401 for anonymous and 403 for users on admin routes; `test_reviewer.py` asserts 401/403/200 for reviewer routes and 403 on reviewer-denied management actions | ☑ |
| AC-12 | `test_rag_chat_streams_grounded_answer_and_persists_messages`, `test_llm_failure_streams_error_and_incomplete_message` and `test_disconnect_persists_incomplete_assistant_message` pass; live `authenticated chat streams, cites, follows up and persists` proves persistence across reload. X1 live Q1/Q2 persisted 4 messages and a second user got 404; no browser reload was run for the real document, explicit logout/login re-authentication is still not covered, and the DB rows were later lost | ◐ |
| AC-13 | `test_auth_routes_are_rate_limited` and `test_rate_limiter_enforces_limit` pass; public/API-key rate limiting is wired but has no named passing limit test recorded yet | ◐ |
| AC-14 | | ☐ |
| AC-15 | B7 answer eval thresholds recorded in D-051: grounded 3/3, invalid-citation leakage 0, no-evidence LLM calls 0, injection delimiting 1/1, rewrite 1/1 | ☑ |
| AC-16 | `test_api_client_key_is_scoped_and_revocable` asserts keyed chat sees only the granted KB and fails after revocation | ☑ |
| AC-17 | `test_archive_is_admin_only_hides_document_and_writes_audit` (401/403, list/detail visibility, audit, immutable versions), `test_restore_clears_archive_marker_and_writes_audit` (409 conflict, audit, restored list), `test_archived_document_is_not_retrievable_until_restored` (SQL retrieval exclusion/reinstatement), Playwright `mock archive removes a document and restore brings it back`, migration `d0651f2a3b4c` down/up | ☑ |
| AC-18 | Proposed E2; no user create/delete/grant/revoke tests until OD-12 is approved | ☐ |
| AC-19 | Proposed E3; no global monitor/KB-explorer tests yet | ☐ |
| AC-20 | Proposed E4; no metrics-event tests until OD-19 is approved | ☐ |
| AC-21 | Proposed E5; no website/DB-source tests until OD-14/OD-15 are approved | ☐ |
| AC-22 | Proposed E6; no config/model-change eval tests yet | ☐ |
| AC-23 | Proposed E7; no MCP/agent execution tests until OD-17 is approved | ☐ |
| AC-24 | Proposed E8; no embed-widget origin/session tests until OD-18 is approved | ☐ |
| AC-25 | Proposed E9; no cross-user transcript tests until OD-13 is approved | ☐ |
| AC-26 | E1 passed its own archive/restore gate; the E5 public-web capture/ingest slice is delivered (D-072/D-073); the remaining E2–E9 items are unimplemented and no MVP or production-readiness claim is made | ◐ |

| FR-WEB-01 | S | post-B6 | ☑ | Permanent browser-free crawler `app.services.web_corpus.WebCorpusCrawler` (httpx, same-host BFS, robots.txt, Inertia props) with CLI `crawl-website`, immutable HTML/normalized captures and a SHA-256 `manifest.json` under `<data>/websites/` (D-072) | `tests/unit/test_web_corpus.py` (8 tests incl. MockTransport crawl); live CLI capture of `https://lda.gop.pk` |
| FR-WEB-02 | S | post-B6 | ☑ | Captured text is an ordinary native-text original extracted by `rag.extraction.TextExtractor`; `CompositeExtractor` routes `.pdf` vs `.txt` (D-073) | `tests/unit/test_text_extractor.py`; `test_web_ingest_registers_pages_and_files_and_is_idempotent` |
| FR-WEB-03 | S | post-B6 | ☑ | Web pages and downloads become separate documents/versions queued through VALIDATE→…→INDEX via admin `POST /api/v1/documents/web-ingest`; SHA-256 dedupe per KB; `source_url` provenance (migration `c3d4e5f6a7b8`, D-073) | `test_web_ingest_registers_pages_and_files_and_is_idempotent` (authz 401/403, 409 without capture, counts, idempotent replay); `test_web_captures_requires_admin_and_reports_manifest` |

## Proposed expansion requirements (documents only; D-055)

| ID | Pri | Phase | Status | Implementation | Tests |
|---|---|---|---|---|---|
| FR-ADM-04 | F | E1 | ☑ | Admin archive/restore lifecycle, migration, contract, generated types, SQL retrieval/list/stats guards, audit and UI archive/restore controls (D-065); full document CRUD remains unapproved | AC-17 API authz/audit/conflict tests, retrieval integration test, migration down/up, Vitest mutation test and Playwright archive/restore flow |
| FR-ADM-05 | F | E2 | ☐ | Proposed user create/delete/grant/revoke; no contract or code authorized | AC-18 planned |
| FR-ADM-06 | F | E3 | ☐ | Proposed global processing monitor; no code authorized | AC-19 planned |
| FR-ADM-07 | F | E3 | ☐ | Proposed KB content explorer; no code authorized | AC-19 planned |
| FR-ADM-08 | F | E4 | ☐ | Proposed operations metrics; no event model authorized | AC-20 planned |
| FR-SRC-01 | F | E5 | ◐ | Public LDA website capture exists via the FR-WEB-01 crawler and manifest (D-072); a multi-source registry/scheduling surface is still not authorized | AC-21 planned; crawler tests and live capture cover the delivered slice |
| FR-SRC-02 | F | E5 | ◐ | Admin-triggered web-document ingestion exists (`POST /documents/web-ingest`, D-073); scheduled/admin-triggered crawl/fetch and refresh remain not authorized | `test_web_ingest_registers_pages_and_files_and_is_idempotent`; AC-21 refresh cases planned |
| FR-SRC-03 | F | E5 | ☐ | Proposed read-only external DB connector; no code authorized | AC-21 planned |
| FR-MDL-01 | F | E6 | ☐ | Proposed task-specific LLM routing; current single adapter unchanged | AC-22, AC-23 planned |
| FR-CFG-01 | F | E6 | ☐ | Proposed embedding model/mode control; no code authorized | AC-22 planned |
| FR-CFG-02 | F | E6 | ☐ | Proposed chunk/retrieval config control; no code authorized | AC-22 planned |
| FR-AGT-01 | F | E7 | ☐ | Proposed MCP registry; no dependency added | AC-23 planned |
| FR-AGT-02 | F | E7 | ☐ | Proposed loop/sequence/reflect schemes; no code authorized | AC-23 planned |
| FR-EMB-01 | F | E8 | ☐ | Proposed external-page widget; no embed route authorized | AC-24 planned |
| FR-CHT-06 | F | E9 | ☐ | Blocked by AC-10 and OD-13; intentionally absent | AC-25 planned |

## Expansion packages (proposed only)

| ID | Status | Scope | Gate |
|---|---|---|---|
| E1 | ☑ | Document archive/restore lifecycle, audit, SQL exclusion and admin UI | OD-11 resolved; D-065 contract/migration gate passed; backend 128 tests, eval 3/3, Vitest 67/67, Playwright 30 passed/4 skipped, build clean; full CRUD not approved |
| E2 | ☐ | User create/delete, grants/revokes and audit | OD-12 + approved authz contract |
| E3 | ☐ | Global processing monitor and KB explorer | Approved read paths; SQL-scoped access |
| E4 | ☐ | Operations metrics dashboard | OD-19 + persisted event contract |
| E5 | ◐ | Website and external DB sources: public LDA crawler + web-document ingestion delivered (D-072/D-073); registry/scheduling/external DB source remain | OD-14/OD-15 for the remaining registry, refresh and DB-source surface |
| E6 | ☐ | Model routing, embedding/chunk/retrieval controls | OD-16/OD-20 + eval gate |
| E7 | ☐ | MCP and agent schemes | OD-17 + dependency/security DECISIONS |
| E8 | ☐ | Embeddable public widget | OD-18 + public-session contract |
| E9 | ☐ | Admin cross-user transcript view | OD-13; remains absent without approval |

## Backend work packages (D-031)

| ID | Status | Implementation | Tests |
|---|---|---|---|
| B0 | ☑ | Phase 0 skeleton, root docs, `.env.example`, `.gitignore`, Compose infra, VS Code settings, `.gitkeep` placeholders | Cross-doc ID/lifecycle checks pass; Compose config parses and all `${VAR}` exist in `.env.example`; gitignore rules verified. Docker daemon is now available: `docker compose config --quiet` passes and postgres/redis are healthy. Mermaid render remains unverified. |
| B1 | ☑ | `backend/` uv-managed Python 3.12 toolchain and lockfile; single `Settings` object; structured JSON logging + request IDs; central error handlers; SQLAlchemy models + Alembic initial migration (pgvector extension, config-derived vector dim, deferred circular FK, HNSW index); ops `/health` and `/ready` with DB/Redis/dim/LLM checks; local `.env` (git-ignored) | ruff + format clean; mypy strict (`rag`) clean; 12 pytest tests (unit/API/integration); migration down/up + `alembic check` clean; uvicorn HTTP smoke (`/health`, `/ready`, 404 error shape) |
| B2 | ☑ | Auth/catalog/document/duplicate/admin routers (19 contract paths); framework-free domain lifecycle + upload validation; `LocalFileStore` with hashed immutable originals; auth service with argon2/JWT/hashed refresh; Redis rate limiting and same-origin/security-header middleware; CLI admin/KB provisioning; D-035…D-038; local source inventory at `docs/LOCAL_SOURCE_INVENTORY.md` | ruff + format clean; mypy strict clean; 36 pytest tests (12 B1 + 24 B2) incl. Postgres rollback-per-test, authz matrix, upload/atomic store, lifecycle, dedupe decision, rate limit; migration down/up/check clean; uvicorn + CLI smoke; pre-B3 DB/file reconciliation shows 0 records and only `.gitkeep` files |
| B3 | ☑ | Framework-free `processing` value objects; `PdfExtractor`/`OcrEngine`/`ProcessingQueue` ports; PyMuPDF extraction with configurable page classification; OCRmyPDF target-page subset; deterministic normalization; `ProcessingService` with CAS job/version status and no DB transaction across OCR; Celery worker tasks; OCR provenance migration `b612296c8fb0`; D-039…D-041 | 51 pytest tests (12 B1 + 24 B2 + 15 B3) with generated digital/scanned/mixed/encrypted/corrupt/empty PDFs; ruff + format + strict mypy clean; `alembic check` clean; real Tesseract/Ghostscript OCR smoke; worker import smoke |
| B4 | ☑ | Framework-free `rag.dedupe` (content fingerprint, deterministic MinHash, pure comparison) and `rag.services.detect_duplicates`; `app.services.dedupe_store` with SQL-level same-KB candidate selection; `DEDUPE` step in `ProcessingService` with CAS state (`DUPLICATE_CHECK` → `REVIEW_REQUIRED`/`APPROVED`); review finalization with append-only decisions; D-042/D-043; four new deterministic PDF fixtures | 65 pytest tests (12 B1 + 24 B2 + 15 B3 + 14 B4) incl. exact/renamed/near/same-topic, KB isolation, two-candidate review, append-only history and failed-step retry; ruff + format + strict mypy clean; `alembic check` clean (no new migration) |
| B5 | ☑ | Framework-free `rag.domain.chunking` and `rag.chunking` recursive splitter with character-to-page offsets; `rag.services.chunk_version`; config-driven size/overlap/separators; `app.services.chunk_store` with atomic per-version replacement; `CHUNK` CAS state and enqueue on auto/review approval; D-044 | 79 pytest tests (12 B1 + 24 B2 + 15 B3 + 14 B4 + 14 B5: 9 unit, 4 integration, 1 eval) incl. bounded/deterministic chunks, overlap, page ranges, empty pages, retry idempotency and review hand-off; ruff + format + strict mypy clean; `alembic check` clean (no migration) |
| B6 | ☑ | Framework-free embedding/retrieval value objects, ports and facades; sentence-transformers adapter with tenacity retry; resumable batched pgvector upserts; `EMBED`/`INDEX` CAS orchestration with verified `INDEXED` switch; SQL-filtered retrieval with top-k/threshold/ef_search; D-045/D-046/D-047 | 19 B6 pytest tests (11 unit, 4 indexing integration, 3 retrieval integration, 1 eval); retrieval eval hit@3 1.0 / MRR 0.75 / no-answer 1/1; full suite 98 passed; ruff + format + strict mypy clean; `uv lock --check` and `alembic check` clean (no migration) |
| B7 | ☑ | Framework-free grounded answer engine with versioned prompts, citation validation and no-evidence path; `LlmProvider` port + OpenAI-compatible streaming adapter; chat/conversation/public/API-client routers and services; SSE, honest incomplete messages, hashed public/API credentials and SQL-scoped KB grants; D-048…D-051 | 18 B7 pytest tests (6 unit, 11 API, 1 answer eval); full suite 116 passed; eval 3/3; answer eval thresholds in D-051; 29 B7 paths (30 after D-036); no migration; ruff + format + strict mypy + `uv lock --check` + `alembic check` clean |

## Frontend-first work packages (D-020)

Product FR/NFR/AC rows above stay open until their backend and UI behaviour exists. The rows below track the frontend-first scaffolding itself.

| ID | Status | Implementation | Tests |
|---|---|---|---|
| F0 | ☑ | `frontend/` project-local toolchain, Next shell, rewrites, lockfile | lint · typecheck · Vitest · build · runtime HTTP smoke · Playwright smoke |
| F1 | ☑ | `docs/api/openapi.yaml`, `frontend/src/lib/api/*`, `frontend/src/mocks/*`, `src/app/providers.tsx` | Vitest client/SSE/query-key tests (14) · Playwright mock-on and mock-off (2 each) |
| F2 | ☑ | `src/components/ui/*`, `src/components/layout/*`, `globals.css`, `next/font`, `next-themes`, `/design-system`, `not-found.tsx`, `error.tsx` | Vitest button/badge/states (6) · Playwright axe (2) · responsive 375/768/1280 (3) |
| F3 | ☑ | `(auth)/login`, `(auth)/register`, `src/features/auth/*`, `use-session.ts`, `src/proxy.ts`, registration flag | Vitest auth schemas/errors/redirect/login-form (6) · Playwright validation/UX guard/login+logout/register (4, mock-gated) |
| F4 | ☑ | `(app)/chat`, `(app)/dashboard`, chat feature modules, SSE/mutation API layer, `(public)/public/chat`, config gates, stateful dev fixtures | Vitest 44/44 total; Playwright mock-on 19 pass/1 skip and mock-off 11 pass/9 skip; axe + mobile + stream/error/stop/public flows |
| F5 | ☑ | `(admin)` dashboard/KBs/documents/duplicates, upload/inbox/detail actions, admin API facade, stateful dev fixtures, D-030 | Vitest 60/60 total; Playwright mock-on 27 pass and mock-off 12 pass/15 skips; axe + KB CRUD + upload + detail + decision flows |
| F6 | ☑ | `(admin)/admin/{users,audit,api-keys}`, `(app)/api-info`, `src/features/{users,audit,api-keys}/*`, `src/components/layout/pagination.tsx` | Vitest 75/75 total including user/audit/API-key tables + schemas; backend audit `action`/`target` filter test; `next build` 17 routes; Playwright role-change/key-create flows deferred to F7 |
| F7 | ☑ | Transient-only query retries, query-key invalidation roots, `retry` error boundaries incl. `global-error`, F6 role-change/API-key Playwright flows and axe on management pages (D-066) | Vitest `retry.test.ts`, `query-keys.test.ts` (79/79); Playwright mock suite 36 passed / 4 skipped incl. axe and admin flows; `eslint`/`tsc`/`prettier`/`next build` clean |

## Post-B7 verification (D-052 / D-036 / D-067)

| ID | Status | Implementation | Tests |
|---|---|---|---|
| D-052 | ☑ | Mock-off authenticated/public live chat against the real FastAPI app with deterministic fixture KB/document/chunk and scripted embedding/LLM ports; origin guard uses per-app settings (D-053) | `LIVE_CHAT_E2E=1 NEXT_PUBLIC_API_MOCKING=false NEXT_PUBLIC_PUBLIC_CHAT_ENABLED=true corepack pnpm test:e2e --grep "live chat"` — 3/3 pass: authenticated stream/citations/follow-up/reload persistence, real SSE error and incomplete answer, public citation and second-session isolation |
| D-036 | ☑ | Rate-limited `/auth/refresh` with row-locked same-family rotation, reuse detection and family revocation; browser retries 401 once for JSON and SSE without reading httpOnly cookies | API `test_refresh_*` cases in `test_auth.py`; Vitest `client.test.ts` (retry, failed refresh, credential endpoints) and `stream.test.ts` (unauthorized stream retry); Playwright mock expiry recovery |
| D-067 | ☑ | `TRUSTED_PROXY_IPS` allow-list gates `X-Forwarded-*`; origin compares scheme+authority; cookie-auth unsafe requests without `Origin` are rejected; limiter identity uses the peer unless trusted; startup warning when trust is enabled without an allow-list | `test_proxy.py` (peer/host/scheme/limiter/origin unit cases), `test_live_chat_origin.py` (trusted, unlisted peer, default-off, scheme mismatch), `test_cookie_authenticated_request_without_origin_is_rejected`, `test_config.py` allow-list parsing |

## LDA Chatbot AI Horizon adaptation audit

| ID | Status | Existing implementation | Planned change / verification |
|---|---|---|---|
| LDA-ARCH-01 | KEEP | Modular FastAPI/RAG/Next.js architecture | Preserve; no greenfield rewrite |
| LDA-PUBLIC-01 | DONE (2026-12-14) | `/public` LDA landing, `/public/privacy` notice, suggested questions on `/public/chat`; public sessions and public-KB SQL filtering unchanged; no staff controls | Playwright `public-portal.spec.ts` 4/4 (responsive 375/1280 + axe), `public-chat.spec.ts`; API public isolation/no-evidence tests; Vitest `public-portal.test.tsx` |
| LDA-REVIEW-01 | DONE (2026-12-14) | Separate `reviewer` role; reviewer portal for overview, documents, duplicates and audit; reviewers can reprocess/retry/decide but cannot upload, ingest, archive, restore, manage KBs/users/API keys (D-078) | Backend `test_reviewer.py` (4 passed); Alembic `e7b8c9d0a1f2` down/up/`check`; reviewer frontend routes, 88 Vitest tests and Playwright `reviewer.spec.ts` 3/3 with axe |
| LDA-ADMIN-01 | KEEP / EXTEND | Admin dashboard, KB, document, duplicate, audit, API-key UI/API | Preserve and add only approved CRUD/filter capabilities |
| LDA-DOC-01 | KEEP / EXTEND | Upload, archive/restore, web ingest, duplicate review, processing detail | Add only explicitly approved purge/replace/user lifecycle scope |
| LDA-CHAT-01 | ADD | Own-conversation chat with citations and persistence | Add transcript review, chat filtration, FAQ capture/approval |
| LDA-LLM-01 | ADD | Single config-driven OpenAI-compatible provider | Add registry, task routing, secured credential lifecycle and health |
| LDA-AGENT-01 | OUT OF SCOPE initially | No agent/MCP runtime | Defer until approved agent/operations gates |
| LDA-WIDGET-01 | ADD | Public chat API/session exists | Add embed route/script, CSP/origin policy and public KB allow-list |
| LDA-BRAND-01 | KEEP / TWEAK | Premium design system and existing LDA branding | Controlled token/asset changes only |
| LDA-BASE-01 | DONE (2026-12-11) | Dirty worktree with verified web-ingestion and audit work | Committed `a2c1ce3`; migration down/up on `rag_test`; backend 181 passed / 2 opt-in skips; frontend 81 tests, lint/typecheck/build; docs reconciled; tree clean |

## Document operations follow-up (2026-12-18)

| ID | Status | Implementation | Tests |
|---|---|---|---|
| LDA-DOC-02 | DONE | Captured files show live library status joined by source URL; alphabetical document ordering; 2 s polling while processing; INDEXED renders the pipeline stepper complete | Backend unit 	est_web_captures.py and API 	est_documents.py/	est_reviewer.py (13 passed on disposable `rag_test`); frontend documents Vitest 7 files / 17 tests; live API check (39/39 captured files INDEXED, alphabetical first page, public session 201) |

## Knowledge-base access (2026-12-18)

| ID | Status | Implementation | Tests |
|---|---|---|---|
| LDA-KB-01 | DONE | Per-user KB grants (user_kb_access, admin GET/PUT /users/{user_id}/kb-access); regular users retrieve only granted + public KBs; staff keep full scope; API keys pinned via pi_client_kbs; public chatbot pinnable with PUBLIC_CHAT_KB_IDS; scan targets a chosen KB | Backend 	est_kb_access.py, 	est_documents.py, 	est_admin.py, 	est_auth.py (33 passed on disposable `rag_test`); frontend 38 files / 108 Vitest tests, tsc/eslint clean; live admin grant round-trip |

## LLM model selection (2026-12-18)

| ID | Status | Implementation | Tests |
|---|---|---|---|
| LDA-LLM-02 | DONE | LLM registry + role/KB assignments; chat resolves per principal role and evidence KB; admin UI at `/admin/llm` (side panel); API key write-only | Backend 174 API+unit tests on disposable `rag_test`; frontend 40 files / 114 Vitest tests, tsc/eslint/prettier clean; live admin registration |

## Chat answer formatting (2026-12-25)

| ID | Status | Implementation | Tests |
|---|---|---|---|
| LDA-CHAT-02 | DONE | WhatsApp-style structured answer renderer (headings, nested/ordered lists, GFM tables, accessible bar-chart and flow blocks); inline chunk markers stripped from visible prose; sources grouped once per document with unique sorted pages and `Source: <doc>, page/pages ...` aria labels; prompts and grounding updated so every claim unit is cited and strict pruning preserves Markdown layout (D-080) | Backend unit+eval suite green (2 opt-in skips), ruff and mypy strict clean; frontend tsc/eslint/prettier clean, 44 Vitest files / 130 tests pass including parser/renderer/source grouping/bubble cases and e2e label compatibility |

## Effective RAG configuration display (2026-12-25)

| ID | Status | Implementation | Tests |
|---|---|---|---|
| LDA-CONFIG-01 | DONE | `GET /api/v1/admin/config` reports effective environment-backed `Settings` only (embedding model/dim, `recursive_character` strategy, chunk size/overlap, ordered separators, retrieval top-K/min score, keyword/rerank flags, LLM provider/model); `/admin/embedding-chunk-config` displays these read-only with no edit controls or mutation; ineffective `PATCH /api/v1/admin/config`, override merge, `ConfigPatch` and frontend mutation/form schema removed; legacy `config_overrides` table retained unused pending migration decision (D-083) | API `test_admin_config_get_returns_effective_settings`, `test_admin_config_ignores_legacy_overrides`, `test_admin_config_is_read_only`; Vitest `embedding-chunk-config.test.tsx`; Playwright mock spec `mock chunk configuration page is informational only` passed |