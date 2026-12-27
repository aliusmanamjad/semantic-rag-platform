# ARCHITECTURE
v0.1 · Terse by design. Requirement IDs refer to PRD.md; decisions to DECISIONS.md.

## 1. Overview
Modular monolith: one FastAPI service (`app` = HTTP/auth/chat; `rag` = engine library), Celery workers for ingestion, PostgreSQL+pgvector, Redis, Next.js frontend. No microservices, no separate vector DB.

## 2. Principles
Engine independent of UI (D-002) · backend-enforced authz · originals immutable · idempotent, resumable steps · config over constants · interfaces only where replacement is expected (LLM, embeddings, OCR, PDF extractor, file store) · build only MVP needs.

## 3. System context
```mermaid
flowchart LR
  V[Public visitor] --> FE
  U[User] --> FE
  A[Admin] --> FE
  X[External app] -->|X-API-Key| API
  FE["Next.js<br/>/api proxy"] --> API[FastAPI app]
  API --> PG[(PostgreSQL + pgvector)]
  API --> RD[(Redis)]
  API --> LLM["LLM provider<br/>Ollama / OpenAI-compatible"]
  RD --> W[Celery workers]
  W --> PG
  W --> FS[("data/ volume")]
  API --> FS
```

## 4. Components
```mermaid
flowchart TB
  subgraph app
    RT[api/v1 routers] --> AS[app services: auth, chat, admin]
    WK[workers: celery tasks]
  end
  subgraph rag
    FA[services facade]
    ING[ingestion] --> EXT[extraction] --> OCR[ocr]
    ING --> NRM[normalization] --> DUP[deduplication] --> CHK[chunking] --> EMB[embeddings] --> VS[vector_store]
    RET[retrieval] --> EMB
    RET --> VS
    GEN[generation] --> PRV[providers]
    GEN --> PRM[prompts]
  end
  AS --> FA
  WK --> FA
  FA --> ING
  FA --> RET
  FA --> GEN
```

## 5. Frontend
Next.js App Router, route groups `(auth)`, `(public)`, `(app)`, `(admin)`, `(reviewer)`. Server Components default; TanStack Query for client data; typed client from OpenAPI; RHF+Zod forms; shadcn/ui + Tailwind tokens; `next-themes`. `next.config` rewrites `/api/*` → `BACKEND_INTERNAL_URL`. Chat streaming via `fetch` + ReadableStream (SSE). Provisional contract: `docs/api/openapi.yaml`; generated types: `frontend/src/lib/api/generated.ts`; all UI data access goes through `frontend/src/lib/api`. Dev-only MSW fixtures are gated by `NEXT_PUBLIC_API_MOCKING` (default off, banner visible, never in production builds). Design system: semantic CSS variables in `globals.css`, Radix/CVA primitives in `src/components/ui`, shell chrome in `src/components/layout`, catalogue at `/design-system`. `next/font` supplies typography; `next-themes` supplies light/dark/system themes. UX-only route guards live in `src/proxy.ts` and never authorize. Authenticated chat is `/chat`; public chat is `/public/chat` (D-027). Chat modules call the typed API facade (`ragChat`/`publicChat`), render SSE tokens/sources/errors with abort and explicit states, render WhatsApp-style structured answers (headings, nested lists, tables, charts, flows) with sources grouped once per document and page and without exposing raw chunk ids or document text as instructions, show each answer's evidence level plus a color-coded confidence badge mapped to design tokens (`HIGH`=success, `MEDIUM`=warning, `LOW`=destructive) with visible text labels, and never select KBs or run retrieval in the UI (D-029, D-080, D-082). SSE wire literals and generated discriminators follow D-028; public chat is session-scoped in memory and gated by `NEXT_PUBLIC_PUBLIC_CHAT_ENABLED` (default off).

Admin modules live under `src/features/{admin,knowledge-bases,documents,duplicates}` and call `/api/v1` only through `src/lib/api`; routes under `(admin)` remain thin. The dashboard renders API-reported statistics and activity. KB CRUD maps `access_level` badges from the generated contract. Knowledge-base names and document counts link to `/admin/documents?kb_id=<id>`, which seeds the document library's server-side KB filter. The document library filters/paginates server-side, validates uploads client-side from `NEXT_PUBLIC_MAX_UPLOAD_BYTES`, and polls the API lifecycle: a 202 upload stays in a non-terminal state until backend status confirms progress (D-030), with detail views for versions, jobs, errors and extraction plus reprocess/retry/inbox-scan actions. Duplicate review posts decisions through the typed facade; because the provisional contract has no per-decision history endpoint, the history view shows authoritative current status and audit events with the limitation stated explicitly (D-030). Admin UX guards in `src/proxy.ts` never authorize; backend ownership checks remain mandatory. Reviewed document/duplicate/audit components are reused in reviewer mode; `/reviewer/*` routes sit in the `(reviewer)` group behind a client `RoleGuard` (UX only, D-078). Reviewer mode hides upload, inbox scan, web ingest, archive/restore and KB/user/API-key management while keeping document, job, extraction, duplicate and audit reads plus reprocess/retry decisions. The public LDA portal lives at `/public` with `/public/privacy` and the config-gated `/public/chat` in the `(public)` group: a branded public header/footer, curated corpus topics and example questions, a privacy/model-provider notice, and no administration or reviewer controls. Brand tokens (`--brand`, `--brand-accent`) are the only visual identity change (D-079).

## 6. Backend
`app/api/v1` routers (thin) → `app/services` (transactions, authz context) → `rag.services`. `app/core` (settings, logging, security, errors, rate limit), `app/db` (session, app models: users, tokens, sessions, conversations, messages, api_clients, audit_logs), `app/workers` (Celery app + tasks). `rag/db` owns knowledge-domain models (KBs, documents, versions, jobs, pages, duplicates, chunks, embeddings). Single DB, single Alembic history; `rag` never imports `app`; `uploaded_by`/`reviewed_by` are opaque user UUIDs (no FK).

## 7. Ingestion
Entry points: upload endpoint (stream to `processing/` temp → hash) and inbox scanner (skip `*.part`/young files; `os.replace` into `processing/`). Registry keyed by SHA-256 prevents reprocessing. Steps run as Celery tasks `run_step(version_id, step)`, each guarded by compare-and-set on `document_versions.status`. B3 implements `VALIDATE`, `EXTRACT`, `OCR` and `NORMALIZE`; B4 adds `DEDUPE` with review finalization (D-042/D-043); B5 adds `CHUNK` (D-044); B6 adds `EMBED`/`INDEX` (D-046). Upload, reprocess, retry and inbox scan enqueue the first/next step only after their DB transaction commits.
```mermaid
stateDiagram-v2
  [*] --> DISCOVERED
  DISCOVERED --> VALIDATING
  VALIDATING --> EXTRACTING
  VALIDATING --> REJECTED
  EXTRACTING --> OCR_PENDING: pages need OCR
  EXTRACTING --> NORMALIZING: native text ok
  OCR_PENDING --> OCR_PROCESSING
  OCR_PROCESSING --> NORMALIZING
  NORMALIZING --> DUPLICATE_CHECK
  DUPLICATE_CHECK --> REVIEW_REQUIRED: candidates found
  DUPLICATE_CHECK --> APPROVED: none
  REVIEW_REQUIRED --> APPROVED: admin approves
  REVIEW_REQUIRED --> REJECTED: admin rejects
  APPROVED --> CHUNKING
  CHUNKING --> EMBEDDING
  EMBEDDING --> INDEXING
  INDEXING --> INDEXED
  INDEXED --> [*]
  REJECTED --> [*]
```
Any non-terminal state may go to `FAILED` (error code/message stored); admin retry resumes at the failed step. Immutable originals are content-addressed under `data/documents/<sha256[:2]>/<sha256><suffix>`: `.pdf` for uploads and downloaded files, `.txt` for captured website pages (D-073). `processed/`, `rejected/` and `failed/` are reserved state directories and the original is never overwritten. Website captures keep their own immutable tree under `data/websites/` (D-072). `docs/LOCAL_SOURCE_INVENTORY.md` records local originals and captured website sources for reconciliation (D-038).

## 8. OCR
`OcrEngine.ocr_pages(pdf_path, pages, languages, output_dir, version_id) -> OcrResult(pages, engine, version, languages, artifact_path, created_at, warnings)`. Default: copy only pages classed `OCR_REQUIRED`/`UNCERTAIN` into a subset PDF, run OCRmyPDF/Tesseract, store the output under `OCR_DIR/<version_id>/`, and map recognized text back to the **original** page numbers. Native page text is written under `EXTRACTED_DIR/<version_id>/native/`; normalization writes `page-N.txt`, `canonical.txt` and `metadata.json` under `EXTRACTED_DIR/<version_id>/normalized/`. Page provenance (class, method, engine/version/language/timestamp, warnings, text path) lives in `page_extractions`; the DB transaction is committed before OCR starts and reopened only to persist results. B3 preserves paragraph breaks and page markers; heading/table structure detection is deferred.

## 9. Duplicate detection
`NORMALIZE` enqueues `DEDUPE`, which runs after normalization. L1 compares the file SHA-256 captured at intake; L2 is the SHA-256 of case-folded, whitespace-collapsed canonical text; L3 is a deterministic stdlib MinHash over 5-word shingles, stored as a JSON integer array in `document_versions.minhash` (D-042). Candidates are selected **in SQL** from other non-rejected/non-failed versions in the same KB and compared by `rag.dedupe`/`rag.services.detect_duplicates`; only framework-free values cross that boundary. Each hit → `duplicate_candidates(level, score, source_version, matched_version)` at its strongest level; hits move the source to `REVIEW_REQUIRED`, otherwise it is auto-`APPROVED`. Admin decisions are append-only in `duplicate_decisions`; when all candidates for a source are decided, any rejection makes the document `REJECTED`, otherwise it is `APPROVED` (D-043). An auto-approval or a clean review sweep enqueues `CHUNK` (B5); a rejection never does. B6 consumes `EMBED`/`INDEX`; a failed `INDEX` retries through `EMBED` and recreates consumed downstream jobs (D-046).

## 10. Semantic RAG
Ingestion side: chunking → embeddings → vector_store. B5 chunks normalized pages in framework-free `rag.chunking`: a recursive splitter uses the configured size/overlap/ordered separators, an offset map gives each chunk its `page_start/page_end`, and `seq` is contiguous per version. `app.services.chunk_store` replaces one version's `chunks` rows atomically (D-044). B6 enqueues `EMBED` from `CHUNK`; `rag.embeddings.iter_embedded_batches` yields validated vectors in configured batches and `app.services.PgVectorStore.upsert` inserts only missing vectors for the current model after clearing other-model rows. `INDEX` sets `INDEXED` and `documents.active_version_id` only after chunk/embedding counts match (D-046). Query side: `app.services.RetrievalService` resolves allowed KB IDs, embeds the question, then filters candidates in SQL by KB, active version, `INDEXED` status and current model before deterministic threshold/top-k ranking in `rag.retrieval`. B7 adds a framework-free `AnswerService`: versioned prompt files delimit trusted instructions, chat history and untrusted evidence; LLM citations are regex-checked against retrieved chunk IDs, invalid labels are stripped and the answer becomes `UNCERTAIN`; no evidence returns the configured uncertainty text without calling the LLM (D-048). Grounding reports also drive a reader-facing `confidence` level (`HIGH` when fully grounded, `MEDIUM` when uncertain with at least one supported sentence, `LOW` for no evidence, unsupported answers or fallback text) through `rag.answers.confidence` (D-082). `rag.services` exposes:
```python
class RagService(Protocol):
    def retrieve(self, req: RetrieveRequest, ctx: AccessContext) -> list[RetrievedChunk]: ...
    def answer(self, question: str, chunks: Sequence[RetrievedChunk], ...) -> RagAnswer: ...
    def stream(self, question: str, chunks: Sequence[RetrievedChunk], ...) -> Iterator[RagEvent]: ...
```
`AccessContext` = allowed KB IDs (resolved by `app` from user/session/API key). **Reuse:** (a) import `rag.services` in-process, (b) REST `/api/v1/rag/chat` with cookie or API key, (c) later, deploy `app` without chat/frontend.
```mermaid
sequenceDiagram
  participant C as Client
  participant API as Router
  participant CS as app ChatService
  participant RAG as rag.services
  participant DB as pgvector + conversations
  participant L as LLM
  C->>API: POST /api/v1/rag/chat
  API->>API: principal to AccessContext
  API->>CS: prepare(question, history, ctx)
  CS->>DB: persist user turn
  CS->>RAG: optional follow-up rewrite
  CS->>RAG: retrieve with allowed KBs
  RAG->>DB: filtered top-k from INDEXED chunks
  Note over RAG: threshold, assemble context
  CS->>RAG: answer/stream with delimited evidence
  alt no evidence
    RAG-->>CS: NO_EVIDENCE answer
  else evidence
    RAG->>L: trusted instructions + evidence block + history + question
    L-->>RAG: token stream
    Note over RAG: validate and strip citations
  end
  CS-->>API: framed RagEvent stream
  API-->>C: SSE token/sources/done/error
  CS->>DB: persist assistant COMPLETE or INCOMPLETE
```

## 11. Database
Key tables and constraints:
| Table | Notes |
|---|---|
| users | `role` CHECK in (admin,reviewer,user) (D-078); email unique (citext/lower); `is_active` |
| refresh_tokens | hashed token, family id, expires, revoked_at |
| public_sessions | hashed token, expires_at, created_ip_hash |
| knowledge_bases | `access_level` CHECK; unique name |
| documents | kb_id, title, `active_version_id` |
| document_versions | document_id, version_no, sha256, text_sha256, minhash, `status` CHECK(15 states), file_path, page_count, error_code/message |
| processing_jobs | version_id, step, attempt, status, started/finished, error |
| page_extractions | version_id, page_no, class, method, char_count, ocr engine/version/language/timestamp/warnings, text path |
| duplicate_candidates / duplicate_decisions | level, score, pair of versions; decision append-only (who, when, outcome, note) |
| chunks | version_id, seq, text, page_start, page_end, UNIQUE(version_id, seq) |
| chunk_embeddings | chunk_id PK/FK, model_id, `embedding vector(N)`; HNSW cosine index |
| conversations | `owner_user_id` XOR `public_session_id` (CHECK), title, timestamps |
| messages | conversation_id, role, content, sources jsonb (doc name, page, chunk id snapshot), status, created_at |
| api_clients (+ api_client_kbs) | hashed key, name, revoked_at, KB grants; grant uniqueness enforced by the composite PK (no redundant UNIQUE, which PostgreSQL drops) |
| audit_logs | actor, action, target, metadata, created_at |
```mermaid
erDiagram
  users ||--o{ conversations : owns
  public_sessions ||--o{ conversations : owns
  conversations ||--o{ messages : has
  users ||--o{ refresh_tokens : has
  users ||--o{ audit_logs : acts
  knowledge_bases ||--o{ documents : contains
  documents ||--o{ document_versions : has
  document_versions ||--o{ processing_jobs : runs
  document_versions ||--o{ page_extractions : has
  document_versions ||--o{ chunks : yields
  chunks ||--|| chunk_embeddings : embeds
  document_versions ||--o{ duplicate_candidates : source_of
  duplicate_candidates ||--o{ duplicate_decisions : decided_by
  api_clients }o--o{ knowledge_bases : granted
```

## 12. Vector storage
Single `vector(N)` column, N from config; B1 asserts it in `/ready` by comparing `EMBEDDING_DIM` to the live `pg_attribute.atttypmod` (D-008). HNSW `vector_cosine_ops`; `hnsw.ef_search` set per query. Retrieval SQL joins chunks→versions→documents→KBs and filters: `kb_id = ANY(:allowed)`, `documents.active_version_id = chunks.version_id`, `status='INDEXED'`. Selective filters can reduce ANN recall — use pgvector iterative scan / higher `ef_search` and verify in tests. Model upgrade: new column + re-embed job + switch (documented in SKILLS §11).

## 13. Authentication
Cookies (httpOnly, SameSite=Lax, Secure in prod): `access` (JWT 15 min), `refresh` (opaque, 14 d, path `/api/v1/auth`, hashed at rest, family revoked on logout), `pubsid` (opaque public session). B2 implements the first two plus argon2id, `require_admin`, SQL-level KB visibility and a router-level Origin guard on every unsafe `/api/v1` request; security headers are added to all responses. The Origin guard compares scheme and authority, rejects cookie-authenticated unsafe requests without `Origin`, and honours `X-Forwarded-Host`/`-Proto`/`-For` only when the direct peer is in `TRUSTED_PROXY_IPS` (D-067). D-036 adds a rate-limited `/auth/refresh` route: the presented hash is row-locked, the old token is revoked and a new token is issued in the same family; presenting an already-revoked token revokes the whole family and records `REFRESH_REUSE_DETECTED` (D-054). The browser retries a 401 once through `apiFetch`/`streamSse` and rotates the httpOnly cookies without reading them. B7 resolves `User | PublicSession | ApiClient` into one `AccessContext`: `X-API-Key` and `pubsid` are hashed with SHA-256 and compared without timing leaks, API-client KB grants are resolved at authentication and applied in SQL, and Redis-backed limits cover auth, public session/chat and `/rag/chat` (D-050). Frontend `src/proxy.ts` checks only cookie presence for UX redirects; it is not an authorization boundary.

## 14. API
`/api/v1` · tags: auth, documents, duplicates, knowledge-bases, rag, conversations, users, api-clients, admin, public, ops. Proposed routes follow the brief §11 plus `users`, `api-clients`, `admin/stats`, `/health`, `/ready`. Machine-readable provisional contract: `docs/api/openapi.yaml` (D-020); backend implements all 30 registered paths (29 in B2–B7: 8 B7 paths — conversations ×3, messages, `/rag/chat`, public sessions/chat, API clients ×2 — plus `/auth/refresh` from D-036). B1 serves `/health` and `/ready`; B2 serves the 19 auth/knowledge-base/document/duplicate/admin paths plus the uniform error body (`{"error":{"code","message","request_id"}}`), pagination `limit/offset`, and rate-limits auth routes. Thin routers parse and authorize, then call `app.services`; ORM objects never cross that boundary. The contract declares `CookieAuth`, `PublicSession` and `ApiKeyAuth`; SSE is framed with the D-028 literals. Public endpoints: public chat (session required), auth register/login, health. Management routes require `require_admin`; reviewer read/decision routes use `require_reviewer` (`admin` + `reviewer`) and cover document/version/job/extraction reads, duplicate list/decision, audit logs, admin stats, web-capture reads, reprocess and retry (D-078). API clients are admin-only.

## 15. Background processing
Celery + Redis. Planned queues: `ingest` (validate/extract/normalize/dedupe), `ocr` (low concurrency), `index` (chunk/embed/index). **Current reality (B0–B6):** one `processing` queue handles all implemented steps (`app/workers/{celery_app,queue,tasks,providers}.py`); `acks_late=True`, prefetch 1, `result_expires=86400`. Permanent failures are recorded as `FAILED` jobs and are never retried inside the task; admin retry enqueues a fresh job. Dedicated OCR/index queues, `reject_on_worker_lost`, beat inbox scans and the stuck-version sweeper remain planned. Tasks carry IDs only. Start locally with `celery -A app.workers.tasks:celery_app worker -Q processing --concurrency=1`.

## 16. Chat
Persist user message → run RAG stream → stream tokens → persist assistant message with source snapshot on completion (on disconnect: save partial with `status=incomplete`). History sent to the LLM = last `CHAT_HISTORY_TURNS` turns, kept in a separate prompt section from evidence. Follow-up rewrite is FR-RAG-10 (S). Title derived from first question; rename/delete owner-scoped (hard delete cascades messages).

## 17. Data flow (summary)
Upload/inbox → validate → extract (+OCR) → normalize → dedupe (+review) → chunk → embed → index → retrievable. Question → authz → embed → filtered ANN → threshold → context (B6) → LLM → citation check → persisted answer (B7). Website sources (FR-WEB-01…03) join the same pipeline: `app.services.web_corpus.WebCorpusCrawler` captures HTML/normalized text and downloads, and `app.services.web_ingest.WebCorpusIngestor` registers each page as a `.txt` original and each PDF as a PDF original (D-072/D-073). Both formats use the normal document processing pipeline; a generic `WebSource` registry and external DB sources remain proposed (D-034/FR-SRC).

## 18. Entity relationship diagram
See §11.

## 19. Directory structure
```
semantic-rag-platform/
├─ PRD.md AGENTS.md ARCHITECTURE.md SKILLS.md DECISIONS.md TRACEABILITY.md DEVELOPMENT_LOG.md README.md
├─ .env.example .gitignore docker-compose.yml .vscode/
├─ backend/
│  ├─ pyproject.toml alembic.ini Dockerfile          (B1)
│  ├─ migrations/
│  ├─ src/
│  │  ├─ rag/   domain/ ports/ ingestion/ extraction/ ocr/ normalization/ deduplication/
│  │  │         chunking/ embeddings/ vector_store/ retrieval/ reranking/ generation/
│  │  │         prompts/ providers/ evaluation/ services/
│  │  └─ app/   api/v1/ cli.py core/ db/ schemas/ services/ workers/
│  └─ tests/    unit/ integration/ api/ eval/ fixtures/pdfs/
├─ frontend/    src/app src/components src/features src/lib/api src/mocks src/hooks src/proxy.ts   (frontend-first)
├─ data/        documents/{inbox,processing,<sha-prefix>,processed,rejected,failed} extracted/ ocr/ websites/
├─ docs/        api/openapi.yaml   ops/   LOCAL_SOURCE_INVENTORY.md
└─ scripts/     fixture generation, admin bootstrap helpers
```

## 20. Deployment
Planned Compose services: `postgres`, `redis`, `migrate` (one-shot Alembic), `api`, `worker` (ingest/index), `worker-ocr`, `beat` (optional), `frontend`, `ollama` (profile `llm`). **Current reality (audit 2026-11-29):** Compose defines only PostgreSQL+pgvector, Redis and profile-gated Ollama. API, migration, worker/OCR, beat and frontend Compose services remain unimplemented; run those components locally (§15). Adding them requires a separate approved implementation task. Only `frontend` (via TLS reverse proxy in production) is planned to be publicly exposed; others on the internal network. Volumes: `pgdata`, `redisdata`, `data/`, HF model cache. The planned backend image must include Tesseract (+language packs), Ghostscript and OCRmyPDF deps, running as a non-root user; B3 validates these as local system binaries.

## 21. Security boundaries
| Boundary | Trust |
|---|---|
| Internet → frontend/proxy | untrusted; TLS, rate limits, Origin check |
| Frontend → API | same-origin proxy; API re-authorizes everything |
| API/worker → DB/Redis | internal network only |
| Uploaded PDFs | hostile: validate, size/page caps, extraction in worker processes |
| Retrieved text, LLM output | untrusted data; delimited, citation-checked, never executed |
| LLM provider | cloud mode sends question+retrieved text off-premises (NFR-PRV-04) |

## 22. Scalability
API stateless → scale replicas. Workers scale horizontally (shared `data/` volume; `FileStore` interface enables object storage). HNSW adequate to ~10⁶ chunks on one node; beyond: partitioning by KB, read replicas. Embedding model memory × worker concurrency is the main worker constraint.

## 23. Failure handling
Transient (network, 5xx, lock) → retry with backoff; permanent → `FAILED` + code. Redelivered tasks are no-ops via compare-and-set. Embedding failures resume at failed batch. INDEXED only after counts verified; partial chunks of an unfinished version are invisible to retrieval. LLM unavailable → 503 `LLM_UNAVAILABLE` (or SSE `error`), history intact and the assistant turn persisted as `INCOMPLETE`; no retry occurs after the first streamed token. `/ready` fails on dim mismatch.

## 24. Extension points
Hybrid retrieval (tsvector + RRF) · reranker (cross-encoder) · additional loaders · object storage · per-user KB grants · SSO/MFA · webhooks · eval dashboard · per-model embedding tables.

## 25. Expansion boundaries (documents only, 2026-11-29)
E1 is implemented as the separate archive/restore gate approved by OD-11/D-065. The E5 public-website capture and ingestion slice is implemented under D-072/D-073 (crawler CLI, capture manifest, admin `web-ingest`, `source_url` provenance); the remaining E2–E9 items in PRD §20 stay planned and authorize no further contract, schema, config, generated-type, endpoint or deployment change by this section.

- **E1 admin control (implemented):** admin-only `DELETE /documents/{doc_id}` and `POST /documents/{doc_id}/restore` pass through `app.services` → SQL, set or clear `archived_at`/`archived_by`, append audit events, and preserve originals, versions, status and `active_version_id`. Retrieval, default lists, admin stats and dedupe/processing guards apply the archive marker in SQL; admin detail and `include_archived` list access remain explicit. The frontend exposes archive, restore and an archived-view filter.
- **E2 admin control (proposed):** user create/delete/grant/revoke remains admin-only backend routes → services → SQL and waits for OD-12; every future action must append an audit event and enforce authorization in SQL.
- **E3/E4 observation:** global processing monitor, KB explorer and metrics would read authoritative version/job/chunk rows and persisted domain events. No Python-side access filtering, UI-inferred success, PII in metrics, or metric definition before OD-19.
- **E5 sources:** the public-web slice is delivered (D-072/D-073): the browser-free crawler and web ingestor are provenance-bearing and feed the existing normalize → dedupe → chunk → embed → index pipeline. A generic `WebSource` registry (D-034), admin-triggered fetch/scheduling and a read-only `ExternalSource` remain proposed; if added they stay framework-free ports under `rag/ports` with adapters in `app/services`. The LLM never authors or executes a scrape; allow-list, robots/permission, credentials and refresh come from OD-14/OD-15.
- **E6/E7 model and agent control:** task routing extends the existing `LlmProvider` port; MCP tools and loop/sequence/reflect schemes need separate dependency, licence and security decisions. No DB transaction may span an LLM, fetch or tool call; tool output is untrusted data; config/model changes require eval evidence and atomic reindex.
- **E8 embed:** a public-only widget uses the existing public-session contract, origin allow-list, `frame-ancestors`/CSP and rate limits. It cannot reach auth/admin cookies or privileged routes.
- **E9 transcripts:** an admin cross-user chat view is blocked by AC-10 and OD-13 and remains absent unless explicitly approved.

When a package is approved, follow §3 dependency direction and §6 directory rules: extend existing `rag/ports`, `rag/services`, `app/api/v1`, `app/services` and `frontend/src/features` paths; create no new top-level directory. Changes to contracts require regeneration, schema changes require Alembic, and chunk/embedding/retrieval/prompt changes require recorded eval results.

## 26. Effective configuration reporting (2026-12-25)
`GET /api/v1/admin/config` reports the effective, read-only pipeline configuration from environment-backed `Settings`: embedding model/dimension, the implemented `recursive_character` chunking strategy, chunk size/overlap, ordered separators, retrieval top-K/min score, keyword-search and rerank flags, and LLM provider/model. `/admin/embedding-chunk-config` renders these values as informational cards with no edit controls. There is no runtime config override path: `PATCH /api/v1/admin/config`, the override merge and the frontend edit mutation/schema were removed (D-083). The legacy `config_overrides` table remains in the schema unused pending a migration decision. Any future admin-editable configuration must still satisfy D-062/OD-20 (versioning, eval gate, atomic reindex).
