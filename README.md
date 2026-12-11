# Semantic RAG Platform

PDF knowledge bases → OCR/extraction → dedupe → chunk → embed (pgvector) → grounded, cited chat. RAG engine is a reusable service; the chatbot is one client.

## Docs (read order for agents: AGENTS.md first, then only what the task needs)
| File | Purpose |
|---|---|
| PRD.md | Requirements (IDs), acceptance criteria, open decisions |
| AGENTS.md | Rules for AI coding agents |
| ARCHITECTURE.md | Components, flows, ERD, deployment |
| SKILLS.md | Implementation playbook per area |
| DECISIONS.md | Decision log (ADR-lite) |
| TRACEABILITY.md | Requirement → code → test status |
| DEVELOPMENT_LOG.md | What was done, tests, next task |
| docs/LOCAL_SOURCE_INVENTORY.md | Local memory of PDF originals and captured website sources |

## Prerequisites
Docker + Compose v2, Python 3.12 + [uv](https://docs.astral.sh/uv/), Node LTS + pnpm, VS Code (recommended extensions are prompted).

## Phase 0 quick start (infra only)
```bash
cp .env.example .env
# set POSTGRES_PASSWORD and JWT_SECRET:  openssl rand -hex 24 / openssl rand -hex 32
docker compose up -d postgres redis
docker compose ps            # both should be "healthy"
docker compose --profile llm up -d ollama && docker compose exec ollama ollama pull qwen3:8b   # optional local LLM
```
Note: with a cloud LLM configured, retrieved document text and questions leave your infrastructure.

The current Compose stack provides only PostgreSQL with pgvector, Redis, and optional Ollama (`--profile llm`). API, migration, worker, beat, and frontend Compose services remain unimplemented; run those components directly as described below. Adding them requires a separate approved implementation task.

## Layout
`backend/src/rag` engine (framework-free) · `backend/src/app` FastAPI + workers · `frontend` Next.js · `data/` runtime files (git-ignored) · `docs/` api + ops.
Drop PDFs in `data/documents/inbox/` (copy as `*.part`, rename when complete), then trigger a scan from the admin dashboard.
Capture the LDA website and its downloads with `uv run python -m app.cli crawl-website --url https://lda.gop.pk`, then use **Add corpus to library** in the documents section (admin `POST /api/v1/documents/web-ingest`). Each captured page and file becomes a separate document and runs the normal pipeline; `PROCESSING_MODE=inline` drains steps inside the API for single-node runs instead of requiring a Celery worker (D-072/D-073).

## Backend development (B1+)
Dependencies are installed **project-locally** with uv (Python 3.12). No global Python packages are required:

```bash
cd backend
uv venv --python 3.12          # uv manages the interpreter locally
uv sync                        # installs from uv.lock
uv run ruff check src tests migrations
uv run ruff format --check src tests migrations
uv run mypy
uv run --group dev pytest       # integration tests need Postgres+Redis up
uv run alembic upgrade head
uv run uvicorn app.main:app --reload   # http://127.0.0.1:8000/health
```

**Test database safety (D-070).** The test suite truncates every table in the database selected by `POSTGRES_DB`, so it now fails closed unless that database name is explicitly test-only (`*_test` or `test_*`). Point it at a disposable database, for example `POSTGRES_DB=rag_test uv run --group dev pytest` (PowerShell: `$env:POSTGRES_DB='rag_test'; uv run --group dev pytest`). A stray full-suite run against the default `rag` database destroyed the X1 evidence rows on 2026-12-08; that incident is why the guard exists.

`POSTGRES_PASSWORD` and `JWT_SECRET` are generated into the local `.env` (never committed). `LLM_MODEL` defaults to `qwen3:8b` via the OpenAI-compatible Ollama endpoint at `http://localhost:11434/v1`. If `localhost` resolves to an unreachable IPv6 address, use `127.0.0.1` in `.env`; `POSTGRES_CONNECT_TIMEOUT_SEC` bounds connection attempts either way. When the API is reached through the Next.js `/api` rewrite, set `TRUST_PROXY_HEADERS=true` and list the proxy's direct address in `TRUSTED_PROXY_IPS` (for example `127.0.0.1,::1`); forwarded headers from any other peer are ignored. Website sources are implemented by the permanent crawler and the web-ingest endpoint (D-072/D-073).

B2 implements the auth, knowledge-base, document, duplicate and admin paths from `docs/api/openapi.yaml` (19 paths). Registration creates only `user` accounts; no admin is bootstrapped automatically. Provision one explicitly with the local CLI (the password is prompted when `--password` is omitted):

```bash
uv run python -m app.cli create-admin --email you@example.com
uv run python -m app.cli create-kb --name Inbox --access-level private
```

The `INBOX_DEFAULT_KB_NAME` knowledge base must exist before `/api/v1/documents/inbox-scan` can enqueue files. Uploaded files are staged as `*.part` and committed with `os.replace` into SHA-256-addressed storage; originals are never modified. A `202` upload is only `DISCOVERED` — processing advances asynchronously via Celery. Same-origin checking protects all unsafe `/api/v1` requests; auth routes are additionally rate-limited in Redis.

B3 implements `VALIDATE → EXTRACT → OCR → NORMALIZE`; B4 adds `DEDUPE` with same-KB exact/content/near-duplicate review; B5 adds page-aware `CHUNK`; B6 adds `EMBED`/`INDEX` and filtered pgvector retrieval. B7 adds grounded, citation-checked chat: versioned prompts delimit untrusted evidence, no evidence returns an uncertainty response without calling the LLM, SSE streams `token`/`sources`/`done`/`error`, and failed or disconnected streams persist an incomplete assistant message. Authenticated/API-key chat is `POST /api/v1/rag/chat`; public sessions and chat are config-gated by `PUBLIC_CHAT_ENABLED` and use a session cookie. API keys are admin-created at `/api/v1/api-clients`, shown once and stored only as SHA-256. Start one worker alongside the API and Redis:

```bash
uv run celery -A app.workers.tasks:celery_app worker -Q processing --concurrency=1
```

OCR needs the Tesseract and Ghostscript binaries on `PATH` plus the configured language packs (`OCR_LANGUAGES`, default `eng`); thresholds and timeouts are in `.env.example`. Deterministic test PDFs are generated by `uv run python tests/fixtures/generate.py <dir>` — no real document is required.

## Frontend development (F0+)
Dependencies are installed **project-locally** in `frontend/node_modules` via pnpm; nothing is installed globally. `packageManager` pins pnpm 12.23.0. Where Corepack shims cannot be installed, run `corepack pnpm` from `frontend/`:

```bash
cp frontend/.env.example frontend/.env.local
cd frontend
corepack pnpm install
corepack pnpm dev        # http://127.0.0.1:3000
corepack pnpm lint
corepack pnpm typecheck
corepack pnpm test
corepack pnpm test:e2e
corepack pnpm build
```

`BACKEND_INTERNAL_URL` is the same-origin rewrite target for `/api/*`, `/health`, and `/ready`. `NEXT_PUBLIC_API_MOCKING` is a non-secret dev/test flag (default `false`) and is ignored in production builds. Enable it only in development/test:

```bash
NEXT_PUBLIC_API_MOCKING=true corepack pnpm dev   # or =1; visible "Mock API" banner; fixture responses only
```

`NEXT_PUBLIC_REGISTRATION_ENABLED` (default `true`) and `NEXT_PUBLIC_PUBLIC_CHAT_ENABLED` (default `false`) are non-secret UI flags. Authenticated chat is `/chat`; public chat is `/public/chat` and is in-memory for the active session only (D-027/D-029).

UI types come from `docs/api/openapi.yaml` (provisional contract, D-020). After changing it, run `corepack pnpm generate:api-types`; never hand-edit `src/lib/api/generated.ts`.

## Status
See DEVELOPMENT_LOG.md. Work proceeds phase by phase with approval gates. The frontend-first plan is in `docs/FRONTEND_FIRST_PLAN.md`: F0–F7 are complete. Backend packages B0–B7 are implemented; B7 (grounded answers, SSE chat, persistence, public sessions and API keys) was accepted on 2026-11-29.

The repository is currently in the **LDA Chatbot AI Horizon audit and planning stage**. The actual baseline is inventoried in `BASELINE_INVENTORY.md`; proposed changes are in `CHANGE_REGISTER.md`, `SPRINTS.md`, `UI_CATALOG.md`, and `REGRESSION_MATRIX.md`. No implementation work is authorized until the owner approves the change plan.

D-052 live-chat end-to-end verification, D-036 refresh rotation/reuse detection and D-067 trusted-proxy hardening are complete: mock-off Playwright verified authenticated and public SSE tokens/sources/errors, citations, conversation persistence and public-session isolation against the real FastAPI app using deterministic fixtures (3/3), the browser rotates httpOnly refresh cookies once on 401 for JSON and SSE, and `X-Forwarded-*` headers are honoured only from allow-listed proxy peers. X1 was re-run on the real stack on 2026-12-08: a real PDF reached `INDEXED` with 394 chunks and 394 embeddings and all seven X1 acceptance criteria passed, with the evidence recorded in DEVELOPMENT_LOG.md (gate approval is still pending). Website ingestion is implemented (D-072/D-073): the crawler captures the LDA site, and captured pages/files are ingested as separate documents that run the normal pipeline. D-068 (reasoning effort), D-070 (fail-closed test database) and D-071 (retrieval threshold 0.83) are recorded. The project is **not yet MVP-complete**: D-069/D-070 ratification, PyMuPDF licensing (D-018/OD-10), remaining answer-quality calibration (OD-01/OD-02/OD-08), retention/performance decisions and the X2–X10 packages remain open. No production-scale quality claim is made.

## Repository
`lda-AI` is a private repository for AI-based services supporting LDA's internal application. This project is one component of that repository.
