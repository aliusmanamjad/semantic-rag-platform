# SKILLS — Implementation playbook
Terse by design. Each skill: **Purpose · Tech · Conventions · Pitfalls · Tests · Output**.

## The Four Principles
Apply to every feature, new and already done. Derived from Karpathy's observations about LLM coding mistakes:

1. **Think Before Coding** — surface assumptions, ask when unclear.
2. **Simplicity First** — avoid overengineering; write minimal necessary code.
3. **Surgical Changes** — modify only what the request requires.
4. **Goal-Driven Execution** — define success criteria and verify.

### 1. Frontend development
- **Purpose:** typed, accessible UI that only calls `/api/v1`.
- **Tech:** Next.js App Router, TS strict, TanStack Query, RHF+Zod, openapi-typescript.
- **Conventions:** Server Components default; route groups `(auth)(public)(app)(admin)`; all calls via `lib/api`; invalidate query keys after mutations.
- **Pitfalls:** secrets in `NEXT_PUBLIC_*`; treating route guards as security; stale cache; theme hydration mismatch.
- **Tests:** vitest+RTL components; Playwright login/upload/chat.
- **Output:** typed pages, no `any`, lint/tsc clean.

### 2. Premium UI implementation
- **Purpose:** polished SaaS look, consistent.
- **Tech:** Tailwind theme tokens (CSS vars), shadcn/ui, Lucide, `next/font`, `next-themes`.
- **Conventions:** one type pair; 4/8px spacing scale; radius/shadow tokens; skeleton/empty/error state for every view; `aria-live` for streaming.
- **Pitfalls:** ad-hoc colors/spacing; layout shift; low contrast; missing focus rings.
- **Tests:** check at 375/768/1280 px; axe on core flows.
- **Output:** tokens file + component catalogue.

### 3. FastAPI modular backend
- **Purpose:** thin HTTP layer over services.
- **Tech:** FastAPI, Pydantic v2, pydantic-settings, lifespan.
- **Conventions:** router → service → `rag.services`; DI via `Depends`; request-ID middleware; central exception handlers; schemas separate from ORM.
- **Pitfalls:** blocking calls in `async def`; logic in routers; model loading outside lifespan; leaking ORM objects.
- **Tests:** httpx TestClient with dependency overrides.
- **Output:** versioned routers, tagged OpenAPI, response models.

### 4. PostgreSQL & SQLAlchemy
- **Purpose:** correct, indexed persistence.
- **Tech:** SQLAlchemy 2 `Mapped[]`, psycopg3, Postgres 16.
- **Conventions:** UUID PKs, `timestamptz`, explicit `ondelete`, CHECK for enums (non-native), `selectinload` for relations, session per request/task, transactions in services.
- **Pitfalls:** lazy load after session close; transaction held during LLM/OCR; unindexed FKs; N+1.
- **Tests:** real Postgres+pgvector; rollback per test.
- **Output:** models + repositories with constraints.

### 5. Database migrations
- **Purpose:** reproducible schema.
- **Tech:** Alembic, `pgvector.sqlalchemy.Vector`.
- **Conventions:** autogenerate then review; one concern per migration; first migration `CREATE EXTENSION IF NOT EXISTS vector`; index DDL via `op.execute`; CI runs `upgrade head` and `downgrade base`.
- **Pitfalls:** autogenerate misses vector types/indexes; HNSW build locks large tables (`CONCURRENTLY`, outside txn); editing applied migrations.
- **Tests:** migrate up/down on empty DB.
- **Output:** linear history.

### 6. PDF processing
- **Purpose:** reliable per-page text and page classification.
- **Tech:** PyMuPDF behind `PdfExtractor` (D-018).
- **Conventions:** check `%PDF-`, `needs_pass`, page cap before extraction; `get_text(sort=True)`; image coverage via page images; run in worker processes with `max_tasks_per_child`.
- **Pitfalls:** garbage text layers (replacement chars, mojibake); invisible OCR layers; rotated/huge pages; native-code crashes on hostile files; AGPL licensing.
- **Tests:** digital, scanned, mixed, encrypted, corrupt, empty fixtures.
- **Output:** `PageExtraction(page_no, text, class, metrics)`.

### 7. OCR integration
- **Purpose:** OCR only what needs it.
- **Tech:** OCRmyPDF, Tesseract, Ghostscript.
- **Conventions:** `OcrEngine` protocol; build subset PDF of target pages; record engine/tesseract versions, languages, warnings; output in `OCR_DIR`.
- **Pitfalls:** missing language packs in image; `skip_text` skipping garbage-text pages; CPU/time; timeouts.
- **Tests:** rasterized-scan fixture recovers text; mixed PDF OCRs only flagged pages.
- **Output:** `OcrResult` + stored artifacts.

### 8. Document normalization
- **Purpose:** clean text, keep structure.
- **Tech:** stdlib `unicodedata`, regex.
- **Conventions:** NFC; strip control chars; join hyphenated line breaks conservatively; collapse spaces, keep `\n\n`; pure deterministic function.
- **Pitfalls:** de-hyphenating real hyphens ("e-mail"); stripping headers/footers blindly; losing page numbers.
- **Tests:** golden input/output pairs.
- **Output:** `NormalizedPage` list + canonical text for fingerprinting.

### 9. Duplicate detection
- **Purpose:** flag, never silently drop.
- **Tech:** stdlib `hashlib` + deterministic universal-hash MinHash (no `datasketch`; D-042/D-043).
- **Conventions:** L1 file SHA-256; L2 SHA-256 of casefolded whitespace-collapsed text; L3 MinHash 5-word shingles, Jaccard vs same-KB versions; append-only decisions.
- **Pitfalls:** empty-text docs; threshold untested; flagging mere topic overlap; revisions of same policy (expected → review).
- **Tests:** exact, renamed, near-dup (edited paragraph), same-topic-different-doc (must not flag).
- **Output:** `duplicate_candidates` rows.

### 10. Chunking strategies
- **Purpose:** retrievable units with provenance.
- **Tech:** custom recursive splitter.
- **Conventions:** separators `\n\n`, `\n`, `. `, ` `; size/overlap from config; char→page offset map gives `page_start/page_end`; deterministic `(version_id, seq)`.
- **Pitfalls:** overlap ≥ size; lost page mapping; chunk exceeding model max tokens; tiny trailing chunks.
- **Tests:** property tests (coverage, overlap, page ranges).
- **Output:** `Chunk` list.

### 11. Embedding providers
- **Purpose:** swappable, validated embeddings.
- **Tech:** sentence-transformers.
- **Conventions:** `EmbeddingProvider{model_id, dim, embed_documents, embed_query}`; load once per process; normalize vectors; model-specific prefixes inside provider; verify dim == config == column; track batch status. Upgrade path: add new column → backfill job → switch config → drop old.
- **Pitfalls:** model download at runtime (cache `HF_HOME`); memory × worker concurrency; forgetting normalization for cosine.
- **Tests:** deterministic fake provider (unit); one slow real-model test.
- **Output:** provider + batch indexer with resume.

### 12. pgvector operations
- **Purpose:** fast filtered ANN search.
- **Tech:** pgvector HNSW, `<=>` cosine.
- **Conventions:** `ORDER BY embedding <=> :q LIMIT k`; score = 1 − distance; set `hnsw.ef_search` per query; `ANALYZE` after bulk loads.
- **Pitfalls:** filters applied after ANN reduce recall (iterative scan/higher ef); ordering expression mismatch skips index; dim mismatch errors.
- **Tests:** seeded vectors verify neighbors and KB/status/access filtering.
- **Output:** `VectorStore.search(query_vec, filters, k)`.

### 13. Semantic retrieval
- **Purpose:** the right evidence, within access.
- **Tech:** pgvector + SQL joins.
- **Conventions:** embed → filtered top-k → threshold → cap per document → assemble labeled context `[S1]…` within `CONTEXT_MAX_CHARS`.
- **Pitfalls:** guessed thresholds (calibrate on eval); one document dominating; context overflow.
- **Tests:** hit@k/MRR on eval set; access-filter tests.
- **Output:** `RetrievedChunk[]` + context string.

### 14. RAG orchestration
- **Purpose:** grounded, safe answers.
- **Tech:** `rag.services`, prompt files.
- **Conventions:** no evidence → NO_EVIDENCE answer, no LLM call; prompt = rules + delimited untrusted evidence + history + question; validate cited sources ⊆ retrieved; return `RagAnswer`.
- **Pitfalls:** mixing history with evidence; trusting model citations; prompt injection from documents; leaking system prompt.
- **Tests:** out-of-scope → uncertainty; injection fixture ignored; citations map to real pages.
- **Output:** `RagAnswer(answer, sources, retrieval_meta, evidence_level, confidence)`.

### 15. LLM integration
- **Purpose:** vendor-neutral generation.
- **Tech:** httpx, OpenAI-compatible `/v1/chat/completions` (Ollama included, D-017).
- **Conventions:** `LlmProvider{complete, stream}`; timeouts; retry only connect/5xx before first token; low temperature; max tokens from config.
- **Pitfalls:** logging prompts with document text; retry after stream start; unbounded output.
- **Tests:** respx-mocked HTTP; stream parsing; error mapping.
- **Output:** provider implementation + contract tests.

### 16. API security
- **Purpose:** safe public surface.
- **Tech:** Pydantic, Redis rate limiting, security headers.
- **Conventions:** streamed upload with cap; sanitized filenames; CORS allow-list; Origin check; generic auth errors; audit log; hashed API keys, constant-time compare.
- **Pitfalls:** trusting `X-Forwarded-For` without proxy config; path traversal; PDF bombs (page/size/time caps).
- **Tests:** malicious filename, oversize, rate-limit, key scope.
- **Output:** middleware + dependencies.

### 17. RBAC
- **Purpose:** enforce who sees what.
- **Tech:** FastAPI dependencies.
- **Conventions:** `current_principal` → `AccessContext`; `require_admin`; ownership in SQL `WHERE`; 404 for foreign resources.
- **Pitfalls:** IDOR; Python-side filtering; forgetting public/API-key paths.
- **Tests:** matrix anon/user/admin/other-user/api-key × every endpoint.
- **Output:** auth module + matrix test.

### 18. Background processing
- **Purpose:** resilient ingestion.
- **Tech:** Celery, Redis.
- **Conventions:** ID-only payloads; compare-and-set status; queues `ingest/ocr/index`; `acks_late`, prefetch 1; exponential backoff; stuck-job sweeper; beat for scans.
- **Pitfalls:** non-idempotent redelivery; visibility timeout < OCR duration; model memory per process.
- **Tests:** eager mode for logic; call each task twice; one real-worker run.
- **Output:** tasks + step registry.

### 19. Chat persistence
- **Purpose:** durable, isolated conversations.
- **Tech:** SQLAlchemy, SSE.
- **Conventions:** owner XOR public session; persist user message first; save assistant message at completion (partial → `incomplete`); store source snapshots (doc name, page), not just chunk IDs.
- **Pitfalls:** orphaned messages on abort; sources lost after reindex; leaking across sessions.
- **Tests:** isolation (user/user, public/public, public/user); delete cascade; single persist per stream.
- **Output:** conversation/message services.

### 20. Testing & RAG evaluation
- **Purpose:** prove behavior, catch regressions.
- **Tech:** pytest, fpdf2/reportlab + PyMuPDF for fixtures, YAML eval set.
- **Conventions:** fixtures generated by `scripts/`; eval items `{question, expected_doc, expected_pages, answerable}`; metrics hit@k, MRR, no-answer accuracy, citation validity; baselines recorded in DECISIONS; `slow` marker.
- **Pitfalls:** eval set too small/leaky; LLM-judge in CI (non-deterministic); changing params without re-running eval.
- **Tests:** the eval suite itself must be reproducible.
- **Output:** eval report per run.

### 21. Docker development
- **Purpose:** one-command reproducible stack.
- **Tech:** Docker, Compose v2.
- **Conventions:** multi-stage, non-root; OCR deps + language packs in backend image; `service_healthy` dependencies; one-shot `migrate` service; `.dockerignore`; pinned tags.
- **Pitfalls:** plain Postgres image (no pgvector); migrations on every replica; CRLF in shell scripts; huge images from model baking.
- **Tests:** `docker compose config`; smoke `up` + `/ready`.
- **Output:** Dockerfiles + compose.

### 22. Debugging & deployment
- **Purpose:** diagnose and operate.
- **Tech:** structured logs, `EXPLAIN ANALYZE`, pg_dump.
- **Conventions:** log request/job/version IDs; `/health` vs `/ready`; reproduce a failed doc via reprocess-from-step; backup = `pg_dump` + `data/` snapshot with restore drill; prod = TLS proxy, secure cookies, env/secret store, resource limits.
- **Pitfalls:** logging document text; untested backups; unpinned images.
- **Tests:** restore drill; failure-injection (kill worker mid-OCR).
- **Output:** runbook in `docs/ops/`.

## Development checklist (per task)
- [ ] Requirement IDs identified · [ ] approach stated (what/why/where/interactions/alternatives)
- [ ] Code + tests · [ ] ruff/mypy (eslint/tsc) · [ ] pytest green · [ ] migration up/down
- [ ] Authz tests · [ ] no hard-coded paths/dims/models/secrets · [ ] original files untouched
- [ ] DEVELOPMENT_LOG, TRACEABILITY, DECISIONS, ARCHITECTURE updated · [ ] stack still runs
