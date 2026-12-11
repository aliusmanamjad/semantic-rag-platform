# Baseline Inventory

## Audit date

2026-12-10; Sprint 0 baseline re-verified 2026-12-11.

## Repository and branch

- Branch: `feat/x1-rerun-premium-ui-web-corpus`
- HEAD: `a2c1ce3` (Sprint 0 baseline commit, 2026-12-11)
- State: clean worktree after Sprint 0
- Database migration head: `c3d4e5f6a7b8`
- Existing application: modular monolith, not a greenfield project

## Verified infrastructure

- PostgreSQL + pgvector is reachable and healthy.
- Redis is reachable and healthy.
- `/health` returns `{"status":"ok"}`.
- `/ready` reports database, Redis, embedding dimension and LLM as ready.
- Docker Compose currently provisions PostgreSQL, Redis and optional Ollama only.
- API, migration, Celery worker, beat and frontend Compose services are not defined.

## Backend modules

| Area | Existing implementation |
|---|---|
| Framework | FastAPI, Pydantic v2, SQLAlchemy 2, psycopg3, Alembic |
| Auth | Admin/user roles, argon2id passwords, access/refresh JWT cookies, public sessions, API keys |
| Authorization | `require_admin`, access context, SQL KB grants and owner-scoped queries |
| Document ingestion | Upload, inbox scan, validate, extract, OCR, normalize, dedupe, chunk, embed, index |
| Web sources | Browser-free crawler, normalized page capture, PDF/download capture, web-to-document ingestion |
| Retrieval | Active INDEXED versions, SQL KB/status filters, pgvector HNSW, top-k and threshold |
| Generation | OpenAI-compatible streaming adapter, Ollama support, citation validation, no-evidence branch |
| Chat | Owner conversations, persisted messages, SSE events, public chat sessions, API-key chat |
| Administration | Stats, users, audit logs, KB CRUD, document actions, duplicate decisions, API clients |

## Database models

Existing authoritative tables include:

- `users`, `refresh_tokens`, `public_sessions`, `api_clients`, `api_client_kbs`
- `knowledge_bases`, `documents`, `document_versions`, `processing_jobs`, `page_extractions`
- `duplicate_candidates`, `duplicate_decisions`
- `chunks`, `chunk_embeddings`
- `conversations`, `messages`
- `audit_logs`

The latest migration adds nullable `documents.source_url` for web provenance.

## Frontend routes

| Route | Experience | Verified capability |
|---|---|---|
| `/login`, `/register` | Authentication | Implemented; responsive premium auth shell delivered |
| `/public/chat` | Public portal | Public chat route exists and is feature-gated |
| `/dashboard`, `/chat`, `/api-info` | Authenticated user | Dashboard, chat and integration information exist |
| `/admin` | Administration | Live dashboard and navigation |
| `/admin/knowledge-bases` | Administration | KB CRUD |
| `/admin/documents` | Administration | Upload, corpus card, status filtering, archive/restore |
| `/admin/documents/[doc_id]` | Administration | Versions, jobs, source, extraction detail |
| `/admin/duplicates` | Operations/review | Candidate list and decision workflow |
| `/admin/users` | Administration | List, role/status update |
| `/admin/audit` | Administration/operations | Audit event table and filters |
| `/admin/api-keys` | Administration | Create and revoke KB-scoped API keys |
| `/design-system` | Development | Component catalogue |

## Existing integrations

- Local Ollama through OpenAI-compatible `/v1/chat/completions`
- Cloud OpenAI-compatible endpoints through the same adapter
- Sentence Transformers embeddings
- PyMuPDF, OCRmyPDF and Tesseract
- Celery/Redis
- PostgreSQL/pgvector
- Public LDA website crawler and download capture

## Tests

- Backend static: Ruff, Ruff format and mypy pass (51 files).
- Backend: full suite passed against disposable `rag_test` on 2026-12-11: 181 passed, 2 opt-in real-model evals skipped.
- Frontend: 81 unit tests passed; lint, typecheck, format and production build pass (17 routes).
- Migration: `c3d4e5f6a7b8` downgrades to base and re-applies; `alembic check` is clean.
- Live ops: `/health` and `/ready` passed during the 2026-12-10 audit; Ollama was not running during the Sprint 0 re-check, so `/ready` was not re-run live.
- Playwright: mock and live-chat evidence exists, but opt-in live runs require explicit configuration; not re-run in Sprint 0.

## Current known limitations

- No distinct reviewer role or reviewer portal; review operations currently share the admin experience.
- No role-based user CRUD: the existing UI and API support list, role change and activation/deactivation, not create/delete/grant workflows.
- No LLM registry or task-level model routing.
- No chat-review queue, FAQ capture or chat filtration.
- No embeddable widget or public LDA KB deployment.
- No complete Compose API, migration, worker or frontend deployment.
- Retrieval quality is acceptable for the X1 gate but has recorded misses.
- D-069 proposed timestamp-fix migration remains unresolved.
- Automated accessibility checks exist; manual WCAG 2.1 AA is not recorded.

