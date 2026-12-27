# PRD — Semantic RAG Platform
v0.1 · Draft for approval · Terse by design. Priority: **M** MVP-mandatory · **S** MVP-if-time · **F** future. Unresolved items: §22 (never assumed).

## 1. Vision
Admins curate PDF knowledge bases (KBs). Users and public visitors query them through a grounded, citation-bearing chatbot. The RAG engine is a reusable service independent of the chat UI.

## 2. Business objectives
BO-1 Launchable single-tenant MVP. BO-2 Reusable RAG engine/API for other apps. BO-3 Trustworthy answers (grounded, cited, "I don't know" when unsupported). BO-4 Low ops burden (Docker Compose, one Postgres). Success metrics/targets: TBD by owner (OD-07).

## 3. Problem
Knowledge locked in PDFs (digital and scanned) is hard to search by meaning. Generic chatbots hallucinate and lack provenance. Ingestion quality (OCR, duplicates, lifecycle) is usually ignored.

## 4. Target users
Admins (knowledge managers) · authenticated users · public visitors · integrating developers (API clients).

## 5. Roles & permissions
Roles stored: `admin`, `reviewer`, `user` (D-078). "Public" = unauthenticated anonymous session. "API client" = key-holder scoped to KBs.

| Capability | Public | User | Reviewer | Admin | API client |
|---|---|---|---|---|---|
| Query `public` KBs | ✓ | ✓ | ✓ | ✓ | if granted |
| Query `authenticated` KBs | ✗ | ✓ | ✓ | ✓ | if granted |
| Query `private` KBs | ✗ | ✗ | ✓ | ✓ | if granted |
| Read document/version/job/extraction detail and audit log | ✗ | own-visible only | ✓ | ✓ | ✗ |
| Decide duplicate candidates; reprocess/retry documents | ✗ | ✗ | ✓ | ✓ | ✗ |
| Upload, inbox scan, web ingest, archive/restore; KB/user/API-key management | ✗ | ✗ | ✗ | ✓ | ✗ |
| Persistent chat history | session only | own | own | own | ✗ |

Enforced in the backend on every route (NFR-SEC-01). Reviewers share the admin read scope (`is_staff`) but not management actions; only an admin can grant or revoke the role.

## 6. Knowledge bases & administration
| ID | Requirement | Pri |
|---|---|---|
| FR-KB-01 | KB has `access_level` ∈ {private, authenticated, public}; admin CRUD | M |
| FR-ADM-01 | Dashboard stats: total/indexed/pending docs, OCR-required, duplicate candidates, failed jobs, chunks, embeddings, recent activity | M |
| FR-ADM-02 | User management: list, change role, deactivate | M |
| FR-ADM-03 | Audit log for admin actions (upload, scan, review, reprocess, role change, key create/revoke); reviewers read the same log | M |

**KB navigation note (2026-12-25):** clicking a knowledge-base name or document count on `/admin/knowledge-bases` opens `/admin/documents?kb_id=<id>` with the document-library KB filter preselected, showing that knowledge base's documents (D-081).

**Effective configuration display note (2026-12-25):** `/admin/embedding-chunk-config` is read-only and reports the effective pipeline configuration actually applied by indexing and retrieval from environment-backed `Settings`: the implemented `recursive_character` chunking strategy, chunk size/overlap, ordered separators, embedding model/dimension, retrieval top-K/min score, keyword-search and rerank flags, and LLM provider/model. There are no edit controls and no runtime config override path; `GET /api/v1/admin/config` backs the display and `PATCH /api/v1/admin/config` is removed (D-083). Admin-editable configuration proposals FR-CFG-01/FR-CFG-02 remain proposed and unapproved; the legacy `config_overrides` table is retained unused pending a migration decision.

## 7. Non-functional requirements
| ID | Requirement | Pri |
|---|---|---|
| NFR-REL-01 | Processing idempotent and resumable; indexing atomic (INDEXED only after all chunks+embeddings stored) | M |
| NFR-OPS-01 | Structured JSON logs with request/job/version IDs; `/health` (liveness) and `/ready` (DB, Redis, embedding dim, LLM reachability) | M |
| NFR-OPS-02 | Full stack runs via Docker Compose; all config via env; no hard-coded paths, models, dims, sizes, credentials | M |
| NFR-MNT-01 | ruff, mypy, eslint, tsc clean; schema changes only via Alembic | M |
| NFR-TST-01 | Test suites per AGENTS.md §13 plus fixture PDFs (digital, scanned, mixed, encrypted, corrupt, empty, duplicate, near-duplicate) | M |
| NFR-TST-02 | RAG eval set with hit@k, MRR, no-answer accuracy, citation validity; thresholds recorded in DECISIONS | M |
| NFR-PRF-01 | Latency/throughput/volume targets | OPEN (OD-07) |

## 8. Document ingestion workflow
Inputs: admin upload or inbox folder. Flow: DISCOVERED → VALIDATING → EXTRACTING → [OCR_PENDING → OCR_PROCESSING] → NORMALIZING → DUPLICATE_CHECK → [REVIEW_REQUIRED] → APPROVED → CHUNKING → EMBEDDING → INDEXING → INDEXED; terminal: REJECTED, FAILED (retryable). APPROVED = cleared for indexing (by admin or automatically when no candidates).

| ID | Requirement | Pri |
|---|---|---|
| FR-ING-01 | Admin upload (drag-drop, browse) with validation feedback and real processing status | M |
| FR-ING-02 | Inbox scan: admin-triggered; optional scheduled (`INBOX_SCAN_INTERVAL_SEC`) | M |
| FR-ING-03 | Inbox files processed only when stable (age guard / `.part` convention), moved atomically, never reprocessed | M |
| FR-ING-04 | Validate extension, `%PDF-` signature, size, page count, readability, encryption, corruption; compute SHA-256; filename/MIME never trusted | M |
| FR-ING-05 | Original PDF stored immutable (content-addressed); never modified by OCR/normalization | M |
| FR-ING-06 | Explicit lifecycle states with validated transitions; per-step retry; errors stored | M |
| FR-ING-07 | Admin reprocess creates a new document version; prior source retained | M |
| FR-ING-08 | Admin can view per-document status, jobs, errors, extraction/OCR results | M |

## 9. Extraction, OCR, normalization
| ID | Requirement | Pri |
|---|---|---|
| FR-EXT-01 | Native extraction per page (PyMuPDF), page numbers preserved | M |
| FR-EXT-02 | Per-page class: NATIVE / OCR_REQUIRED / UNCERTAIN / FAILED from configurable thresholds (chars/page, replacement-char ratio, char distribution, image coverage) | M |
| FR-OCR-01 | OCR only pages that need it (mixed PDFs) through a replaceable `OcrEngine` interface (default OCRmyPDF+Tesseract) | M |
| FR-OCR-02 | OCR output stored separately; record engine, version, language, timestamp, warnings | M |
| FR-NRM-01 | Normalize text; preserve page, document identity, title, filename, extraction method, OCR info, timestamps, paragraph/heading/table boundaries | M |

**B3 implementation note (2026-11-28):** page classification thresholds live in config (`MIN_CHARS_PER_PAGE`, `MAX_REPLACEMENT_CHAR_RATIO`, `MIN_ALNUM_RATIO`, `IMAGE_COVERAGE_OCR_RATIO`, `OCR_ENABLED`, `OCR_LANGUAGES`). B3 preserves page markers, paragraph breaks, provenance and timestamps; explicit heading/table structure detection is deferred and tracked in `TRACEABILITY.md` as partial FR-NRM-01 coverage — no structural markers are invented in extracted text (AGENTS §18).

## 10. Duplicate detection
| ID | Requirement | Pri |
|---|---|---|
| FR-DUP-01 | L1 exact file: SHA-256 | M |
| FR-DUP-02 | L2 content: fingerprint of normalized text | M |
| FR-DUP-03 | L3 near-duplicate: document similarity above configurable threshold | M |
| FR-DUP-04 | Any candidate → REVIEW_REQUIRED; admin approve/reject; no silent overwrite; same topic ≠ duplicate | M |
| FR-DUP-05 | Candidate and decision history retained | M |

**B4 implementation note (2026-11-28):** detection runs in the `DEDUPE` worker step after normalization. L1 uses the intake SHA-256, L2 a case-folded/whitespace-collapsed canonical-text fingerprint, and L3 a deterministic MinHash over configurable word shingles (`NEAR_DUP_JACCARD_THRESHOLD`, `NEAR_DUP_SHINGLE_WORDS`, `NEAR_DUP_MINHASH_PERMS`). Comparison is limited to other versions in the same knowledge base (D-042/D-043). A candidate puts the source in `REVIEW_REQUIRED`; once all its candidates are decided, any rejection blocks indexing and an all-approval sweep clears the document to `APPROVED`. Chunking landed in B5 (D-044); indexing remains B6, so an approved document is not yet indexed.

## 11. Semantic RAG
| ID | Requirement | Pri |
|---|---|---|
| FR-RAG-01 | Configurable chunking (size, overlap, separators) with page-range provenance, version, sequence, embedding model ID | M |
| FR-RAG-02 | Provider-independent embeddings: batch, retry, failed-batch recovery, model/dim tracking, dimension validation; no mixed dims in one index | M |
| FR-RAG-03 | pgvector storage with ANN index; stable IDs linking document/version/chunk/vector | M |
| FR-RAG-04 | Retrieval: top-k, similarity threshold, filters (KB, document, access level, status) | M |
| FR-RAG-05 | Only INDEXED active versions retrievable | M |
| FR-RAG-06 | Answers use retrieved context only; insufficient evidence → uncertainty response without inventing facts | M |
| FR-RAG-07 | Structured response: answer, sources (document name, page, chunk ID, score), retrieval metadata, evidence indicator, confidence level | M |
| FR-RAG-08 | Prompt-injection defence: retrieved text treated as untrusted data; prompts/credentials never exposed | M |
| FR-RAG-09 | LLM provider interface; Ollama and OpenAI-compatible supported via config | M |
| FR-RAG-10 | Standalone-question rewrite from chat history for follow-ups | S |
| FR-RAG-11 | Hybrid retrieval, reranking | F |

**B5 implementation note (2026-11-28):** FR-RAG-01 lands first. `CHUNK_SIZE_CHARS`, `CHUNK_OVERLAP_CHARS` and `CHUNK_SEPARATORS` (pipe-separated order; `\n` = newline, `\s` = space) drive a deterministic recursive splitter over normalized pages. Every chunk records contiguous `seq` and exact `page_start/page_end` from a character offset map; retry replaces one version's rows atomically. An auto-approval or an all-approved review enqueues `CHUNK`, which ends at `EMBEDDING`. Embeddings, pgvector storage, retrieval and generation remain B6/B7, so no document is `INDEXED` yet (D-044).

**B6 implementation note (2026-11-29):** FR-RAG-02…05 land here. `EMBED` uses the configured sentence-transformers provider with `query:`/`passage:` prefixes, fixed-dimension validation and tenacity-bounded transient retries; vectors are produced in configured batches and persisted per batch so a retry resumes only missing chunks. `INDEX` verifies chunk and embedding counts before setting `INDEXED` and switching `documents.active_version_id`; a failed index retries through `EMBED`. `RetrievalService` resolves allowed KB IDs in `app`, embeds the question and filters candidates **in SQL** by KB, active version, `INDEXED` status and current model before deterministic threshold/top-k ranking. Answer generation, structured `RagAnswer`, prompt delimiting, LLM provider, follow-ups and chat persistence remain B7 (D-046/D-047).

**B7 implementation note (2026-11-29):** FR-RAG-06…10 land here. `AnswerService` is framework-free: versioned prompt files delimit trusted instructions, chat history and untrusted evidence; LLM citations are checked against the retrieved chunk set and invalid labels are stripped before the answer is marked `GROUNDED`/`UNCERTAIN`; no evidence returns the configured uncertainty text without calling the LLM. `LlmProvider` is a swappable port with one OpenAI-compatible streaming adapter for Ollama/cloud (D-017/D-033/D-048/D-049). Optional follow-up rewriting is config-gated and feeds both retrieval and generation. The answer eval set records grounded, no-evidence, invalid-citation, injection-in-evidence and follow-up cases.

## 12. Chatbot
| ID | Requirement | Pri |
|---|---|---|
| FR-CHT-01 | Conversations: create, list, get, rename, delete — owner-scoped | M |
| FR-CHT-02 | Messages persisted with timestamps and source snapshots | M |
| FR-CHT-03 | Streaming responses (SSE) with loading/error states | M |
| FR-CHT-04 | Public chat: secure anonymous session, public KBs only, rate-limited, configurable on/off, session-scoped history; public landing/privacy entry never exposes staff routes | M |
| FR-CHT-05 | Chat consumes the RAG service/API only; no retrieval logic in frontend | M |

**Public portal note (2026-12-14):** Sprint 2 adds the `/public` LDA landing page, `/public/privacy` notice and suggested questions on `/public/chat`, reusing the premium shell with controlled brand tokens (D-079). The portal exposes no administration or reviewer controls. Public chat remains public-KB-only and keeps session-scoped in-memory history; an API test proves that a private-only corpus returns `NO_EVIDENCE` without calling the model. Provisioning the LDA corpus into a public knowledge base remains a deployment step.

**B7 implementation note (2026-11-29):** FR-CHT-01…04 land here. Conversation CRUD and paged messages are owner-scoped in SQL; each turn is persisted with monotonic timestamps and an answer source snapshot. SSE frames use the contract literals `token`/`sources`/`done`/`error` (D-028); an LLM error streams `error` and persists an `INCOMPLETE` assistant message, as does client disconnect. Public chat is config-gated, Redis rate-limited, resolves a hashed `pubsid` session, reads public KBs only and keeps a process-local transcript for the active session (D-027/D-029). API clients use hashed `X-API-Key` values with explicit KB grants enforced in SQL; no DB transaction spans an LLM call (D-050).

**Chat answer rendering note (2026-12-25):** Assistant answers render as structured WhatsApp-style chat Markdown: headings, paragraphs, nested/ordered lists, GFM tables, and accessible fenced chart (horizontal bars) and flow (vertical steps) blocks. Inline chunk markers stay in stored content for provenance and grounding validation but are stripped from visible prose; sources are listed once per document with unique sorted pages (`p.`/`pp.`) and accessible `Source: <doc>, page/pages ...` labels. Prompts request a citation on every factual sentence, list item, table row, chart bar and flow step, and grounding treats Markdown structure as layout rather than uncited claims so strict pruning preserves formatting (D-080).

**Public-chat confidence note (2026-12-25):** `RagAnswer` and the SSE `done` contract carry `confidence` (`HIGH`/`MEDIUM`/`LOW`) derived from the grounding verification: `HIGH` for fully grounded answers, `MEDIUM` for uncertain answers with at least one supported sentence, and `LOW` for no evidence, unsupported/uncited answers, empty output or extractive fallbacks; cached answers are `HIGH` because only grounded answers are cached. Each assistant message shows a visible `Confidence: High|Medium|Low` badge color-coded with the design-token `success`/`warning`/`destructive` variants beside the evidence badge, so color is never the only cue (D-082).
| ID | Requirement | Pri |
|---|---|---|
| FR-AUTH-01 | Register, login, logout, `me` | M |
| FR-AUTH-02 | Passwords hashed (argon2id); minimum length configurable | M |
| FR-AUTH-03 | Short-lived access token + rotating refresh via httpOnly cookies; server-side revocation | M |
| FR-AUTH-04 | RBAC (`admin`, `reviewer`, `user`) enforced server-side; reviewer = read + duplicate decisions + reprocess/retry only | M |
| FR-AUTH-05 | Admin bootstrap via CLI only; no default credentials | M |
| FR-AUTH-06 | Rate limits on auth endpoints | M |
| FR-AUTH-07 | Email verification, password reset, MFA/SSO | F |

## 14. API
| ID | Requirement | Pri |
|---|---|---|
| FR-API-01 | Versioned `/api/v1`, OpenAPI, uniform error schema, public vs admin separation | M |
| FR-API-02 | RAG endpoints usable by external apps via hashed, KB-scoped API keys | M |
| FR-API-03 | Integration page/info (may link to generated OpenAPI docs) | S |

**B7 implementation note (2026-11-29):** FR-API-02 lands here: admin-only `/api-clients` issues a key shown once, stores only its SHA-256, and `/rag/chat` accepts either the cookie user or an `X-API-Key` principal whose granted KB IDs are applied in SQL. The provisional contract now declares `CookieAuth`, `PublicSession` and `ApiKeyAuth` security schemes (D-020/D-050).

## 15. Data retention & privacy
| ID | Requirement | Pri |
|---|---|---|
| NFR-PRV-01 | Retention periods configurable, not hard-coded; values pending OD-04 | M |
| NFR-PRV-02 | Users hard-delete their own conversations | M |
| NFR-PRV-03 | No document text, prompts, or secrets in logs at INFO | M |
| NFR-PRV-04 | Admin UI/README and the public portal privacy page state that a configured model provider may receive retrieved text off-premises | M |

## 16. Security
| ID | Requirement | Pri |
|---|---|---|
| NFR-SEC-01 | Backend authorization on all routes; ownership checks in queries (404 for foreign resources) | M |
| NFR-SEC-02 | Input validation (Pydantic/Zod); upload caps; safe filenames; secure storage | M |
| NFR-SEC-03 | Redis-backed rate limiting (auth, public, API keys) | M |
| NFR-SEC-04 | CORS allow-list; security headers; secrets only via env; Origin check on unsafe cookie-authenticated requests | M |

## 17. UI/UX
Premium SaaS look (tokens, typography, rounded cards, subtle gradients/shadows), shadcn/ui base, responsive, accessible.

| ID | Requirement | Pri |
|---|---|---|
| FR-UI-01 | Pages: login, register, admin dashboard, document library, upload, processing monitor, duplicate review, document details, user management, user dashboard, chat, public LDA portal and privacy notice, public chatbot, reviewer overview/documents/duplicates/audit, API info | M |
| FR-UI-02 | No success message before backend processing completes; show OCR/duplicate/indexing status | M |
| FR-UI-03 | Chat: collapsible sidebar, rename/delete, citations, copy answer, streaming, empty/loading/error states | M |
| FR-UI-04 | Light/dark theme | S |
| FR-UI-05 | Accessibility target WCAG 2.1 AA for core flows | S |

## 18. Acceptance criteria
| ID | Criterion |
|---|---|
| AC-01 | Valid PDF reaches INDEXED only after all chunks+embeddings stored; status visible throughout |
| AC-02 | Scanned PDF: pages classed OCR_REQUIRED, OCR'd, text retrievable |
| AC-03 | Mixed PDF: only pages needing OCR are OCR'd |
| AC-04 | Corrupt, encrypted, empty, non-PDF, oversize files rejected with reason; never INDEXED |
| AC-05 | Identical, renamed-identical, and edited near-duplicate flagged for review; same-topic distinct doc not flagged; nothing overwritten |
| AC-06 | Inbox file processed once; repeat scan skips it; partial file ignored |
| AC-07 | Answers cite document+page from INDEXED docs; out-of-scope question yields uncertainty response |
| AC-08 | Instructions embedded in a document do not alter system behavior |
| AC-09 | Public visitor cannot reach non-public KB content or other sessions' chats |
| AC-10 | User A cannot read/rename/delete User B's conversations (404) |
| AC-11 | Admin routes: 401 anonymous, 403 user; reviewer routes: 401 anonymous, 403 user, allowed for reviewer/admin; reviewer receives 403 on upload/ingest/archive/restore/KB/user/API-key management |
| AC-12 | History persists across logout/login; streaming works |
| AC-13 | Rate limits enforced on auth, public, API-key routes |
| AC-14 | Fresh clone → documented steps → stack up; migrations apply and roll back cleanly |
| AC-15 | Eval report meets thresholds recorded in DECISIONS |
| AC-16 | API key queries only its granted KBs |
| AC-17 | E1: document archive/restore follows OD-11 and D-065, is admin-only and audited, never overwrites originals or changes status/active version, and excludes archived documents from retrieval and default lists in SQL |
| AC-18 | Proposed E2: user create/delete/grant/revoke is enforced in SQL, prevents self-escalation, and records every change in the audit log |
| AC-19 | Proposed E3: global processing monitor and KB explorer show authoritative jobs, errors, versions and provenance without exposing unauthorized content |
| AC-20 | Proposed E4: metrics come from persisted event definitions (OD-19), count queries/responses/users/in-progress/daily in-out consistently, and contain no PII |
| AC-21 | Proposed E5: website/DB sources obey allow-list, robots/permission and read-only credential rules; fetch/extract is deterministic, provenance is stored, scripts never execute, and no LLM authors the scrape |
| AC-22 | Proposed E6: model/chunk/embedding/retrieval config changes are versioned, evaluated and applied through atomic reindex/version switch; no mixed models or literal settings in code |
| AC-23 | Proposed E7: MCP tools and loop/sequence/reflect agents are allow-listed, bounded, audited, sandboxed, and treat tool output as untrusted data |
| AC-24 | Proposed E8: the embeddable widget requires no sign-in, reads public KBs only, honours origin allow-list/CSP, is rate-limited, and cannot reach auth/admin cookies |
| AC-25 | Proposed E9: admin cross-user transcript access exists only after OD-13 approval and is SQL-scoped, redacted and audited; otherwise it stays absent |
| AC-26 | Proposed expansion packages never change MVP status or claim production readiness without their own approved gate |

## 19. MVP scope
All **M** requirements. **S** items if schedule allows. Recommended launch gate: Phases 0–7 complete, Phase 8 covers the pages in FR-UI-01 with S items deferred, Phase 9 security + eval pass.

## 20. Future enhancements
FR-AUTH-07, FR-RAG-11, per-user KB grants (OD-03), object storage, SSO, webhooks, eval dashboard.

**Documents-only expansion spec (2026-11-29):** the proposals below are **F** and are **not MVP**. Each needs a separate approved task plus contract/migration/eval work and the open decisions in §22. Already delivered and not re-scoped: common login/sign-up, admin landing page, no-sign-in `/public/chat`, topbar auth/admin discoverability, config-driven chunking/embedding, document list/upload/status and duplicate review.

| ID | Proposed requirement | Pri | Package |
|---|---|---|---|
| FR-ADM-04 | Admin document archive/restore lifecycle (implemented under E1); originals immutable, audit required; further CRUD needs a separate gate | F | E1 |
| FR-ADM-05 | Admin user create/delete/deactivate, role change and explicit grant/revoke after OD-12 | F | E2 |
| FR-ADM-06 | Global processing monitor listing all versions/jobs/statuses/errors | F | E3 |
| FR-ADM-07 | KB content explorer: all KBs, documents, versions and chunk provenance | F | E3 |
| FR-ADM-08 | Operations metrics: total responses/queries, logged-in users, in-progress queries, daily incoming/outgoing counts | F | E4 |
| FR-SRC-01 | Source registry for allow-listed websites and external DB connections; secrets injected/stored without logging | F | E5 |
| FR-SRC-02 | Admin-triggered website fetch/extract into the existing normalized pipeline; no LLM-authored scraping | F | E5 |
| FR-SRC-03 | Read-only external DB connector mapping rows/text into the pipeline with provenance | F | E5 |
| FR-MDL-01 | Task-specific LLM model registry/routing for chat response, website extraction/refine and future agents | F | E6 |
| FR-CFG-01 | Admin-controlled embedding model/mode selection with atomic reindex and eval gate | F | E6 |
| FR-CFG-02 | Admin-controlled chunk size/overlap/separators and retrieval params with eval gate | F | E6 |
| FR-AGT-01 | MCP server registry and tool allow-list with secret handling | F | E7 |
| FR-AGT-02 | Agent scheme catalog (loop, sequence, reflect) with bounded execution and audit | F | E7 |
| FR-EMB-01 | Embeddable no-sign-in widget for external pages with origin allow-list, CSP/CORS and rate limits | F | E8 |
| FR-CHT-06 | Admin cross-user transcript view only after OD-13 privacy approval | F | E9 |

**E1 implementation note (2026-11-29):** FR-ADM-04's removal lifecycle now means reversible archive/restore under OD-11/D-065. The admin contract, migration, generated frontend types, SQL retrieval/list/stats guards, audit events and UI actions are implemented. Originals, versions, status and `active_version_id` are unchanged by archive/restore; E1 does not authorize full document CRUD or any other package.

### Website sources (public-web slice delivered — D-072/D-073; generic registry D-034)
| ID | Requirement | Pri |
|---|---|---|
| FR-WEB-01 | Fetch an allow-listed public/internal web page through a swappable `WebSource` Protocol; store source URL and fetch timestamp; never execute scripts | S |
| FR-WEB-02 | Extract readable text with headings/paragraph boundaries into the same normalized representation as PDF pages, preserving page/section provenance | S |
| FR-WEB-03 | Feed website text through the existing dedupe → chunk → embed → index pipeline; apply KB access controls identically to PDF-derived chunks | S |

**2026-12-10 audit update:** permanent browser-free crawling and web-document ingestion are implemented for public LDA content under D-072/D-073. The public LDA knowledge base and embeddable widget remain unimplemented. Capture is not evidence of a production-quality corpus until each source is reconciled and answer-evaluated.

## 21. Out of scope
Kubernetes/microservices, separate vector DB, multi-tenant orgs, billing, mobile apps, model fine-tuning, voice. Text and web-derived documents are now implemented for ingestion; external database sources, agents and the public widget remain outside MVP scope.

## 22. Open decisions
| ID | Question | Blocks |
|---|---|---|
| OD-01 | Corpus languages (e.g., Urdu?) and size → embedding model, OCR language packs | Phase 4, 6 |
| OD-02 | LLM choice and hardware (GPU? cloud allowed?) | Phase 6 |
| OD-03 | Do all logged-in users see all `authenticated` KBs, or per-KB grants? | Phase 6 |
| OD-04 | Retention for conversations, documents, audit logs; account deletion behavior | Phase 7 |
| OD-05 | Public chat limits: rate values, session TTL, which KBs | Phase 7 |
| OD-06 | Registration policy: open signup vs admin-approved vs domain-restricted (open signup grants access to `authenticated` KBs) | Phase 2 |
| OD-07 | Performance targets, max upload size/pages, expected volume, success metrics | Phase 9 |
| OD-08 | Near-dup threshold; whether exact duplicates need review or auto-reject | Phase 5 |
| OD-09 | Production hosting target and TLS/proxy | Phase 10 |
| OD-10 | PyMuPDF is AGPL-3.0/commercial: confirm licensing is acceptable for a commercial deployment (see DECISIONS D-018) | Phase 4 |
| OD-11 | Resolved 2026-11-29: document deletion is soft-delete/archive; originals and versions are retained, restore is supported, and archived documents are excluded from retrieval and default lists (D-065) | E1 — resolved |
| OD-12 | Privilege model: global roles only vs per-KB/per-action grants; who may grant/revoke; user delete behavior | E2 |
| OD-13 | May an admin read other users' chat transcripts? If yes, scope, redaction, retention and audit | E9 |
| OD-14 | Website source policy: allow-list, robots/permission, crawl depth, refresh cadence, ownership of extracted text | E5 |
| OD-15 | External DB source policy: read-only credentials, network allow-list, schema/table mapping and refresh | E5 |
| OD-16 | LLM registry: model/provider per task, key storage, fallback, cost/latency and eval limits | E6, E7 |
| OD-17 | MCP/agent policy: tool allow-list, sandbox, loop/reflect bounds, stop conditions and audit | E7 |
| OD-18 | Widget policy: origin allow-list, `frame-ancestors`/CSP, public-session TTL, rate limits and branding | E8 |
| OD-19 | Metrics definitions: query/response counting, "logged-in users" meaning, in-progress state, daily in/out direction, timezone and retention | E4 |
| OD-20 | Runtime config ownership: admin-editable vs deploy-time env, approval workflow and eval evidence | E6 |
