# DEVELOPMENT_LOG

## 2026-11-28 — Phase 0: Project foundation
**Completed:** directory skeleton; PRD, AGENTS, ARCHITECTURE, SKILLS, DECISIONS, TRACEABILITY; `.env.example`, `.gitignore`, `docker-compose.yml` (postgres+pgvector, redis, optional ollama), README, `.vscode` settings.
**Files:** all root docs, `.env.example`, `.gitignore`, `docker-compose.yml`, `README.md`, `.vscode/*`, `.gitkeep` placeholders under `backend/`, `frontend/`, `data/`, `docs/`, `scripts/`.
**Tests performed (results):**
- Cross-doc reference check: all FR/NFR/OD/D IDs referenced in any doc exist in PRD/DECISIONS — pass (0 dangling).
- Lifecycle: all 15 states present in PRD and ARCHITECTURE — pass.
- `docker-compose.yml` parses as YAML; every `${VAR}` it uses exists in `.env.example` — pass.
- `.gitignore` (verified in a clean git repo): 40/40 `.gitkeep` tracked; `.env` and files in `inbox/`, `ocr/`, `extracted/` ignored; `.env.example` tracked — pass.
- TRACEABILITY generated from PRD: 68 requirements, 16 acceptance criteria.
- **Not run:** `docker compose up` (no Docker daemon in the authoring environment); Mermaid diagrams not render-tested. Verify both locally.
**Outstanding:** open decisions OD-01…OD-10 (PRD §22); D-007 and D-018 provisional/open; compose not run against a Docker daemon in the authoring environment.
**Next task:** Phase 1 — backend foundation (FastAPI, config, SQLAlchemy, Alembic + pgvector extension, logging, health/ready). **Awaiting approval.**

## 2026-11-28 — Frontend-first plan
**Completed:** reviewed all project docs and the empty `backend/`/`frontend/` skeletons; wrote `docs/FRONTEND_FIRST_PLAN.md` (tech stack, contract, F0–F7 work packages, tests, risks, definition of done); proposed D-020…D-022.
**Files:** `docs/FRONTEND_FIRST_PLAN.md`, `DECISIONS.md`.
**Tests performed (results):**
- Registry versions checked via `npm view` (Next 16.4.6, React 19.3.1, Tailwind 4.3.5, TS 7.0.2, Vitest 5.1.2, Playwright 1.65.1, openapi-typescript 7.13.0) — recorded in the plan.
- Environment: Node v24.14.1, Corepack 0.34.6, Python 3.10.2 (project needs 3.12 via uv), Docker CLI 29.3.1 (daemon not tested), `pnpm` not on PATH — recorded as risks.
- No code/lint/test run: repository still has no `package.json` or source files.
**Outstanding:** approval of the plan and D-020…D-022; OD-01…OD-10; backend phases still implement the contract; end-to-end verification deferred until backend exists.
**Next task:** F0 — frontend tooling & bootstrap. **Awaiting approval.**

## 2026-11-28 — F0: Frontend tooling & bootstrap
**Completed:** pnpm project-local install (no global packages); pinned `package.json` + `pnpm-lock.yaml` + `pnpm-workspace.yaml`; TS strict config; Next.js App Router shell with design-token CSS; Tailwind v4/PostCSS; ESLint flat config; Prettier; Vitest+RTL setup and one unit test; Playwright config + smoke spec; `/api`, `/health`, `/ready` rewrites via `BACKEND_INTERNAL_URL`; `frontend/.env.example`; README dev instructions; D-023 version pins.
**Files:** `frontend/package.json`, `pnpm-lock.yaml`, `pnpm-workspace.yaml`, `tsconfig.json`, `next.config.ts`, `next-env.d.ts`, `postcss.config.mjs`, `eslint.config.mjs`, `.prettierrc.json`, `.prettierignore`, `.env.example`, `vitest.config.ts`, `vitest.setup.ts`, `playwright.config.ts`, `e2e/smoke.spec.ts`, `src/app/{layout.tsx,page.tsx,globals.css}`, `src/lib/utils.ts`, `src/lib/utils.test.ts`, `.gitignore`, `README.md`, `docs/FRONTEND_FIRST_PLAN.md`, `DECISIONS.md`.
**Tests performed (results):**
- `corepack pnpm install` — pass (464 packages, content-addressable store `D:\.pnpm-store\v11`, virtual store `node_modules/.pnpm`; nothing global).
- `corepack pnpm build` — pass (Next 16.4.6 Turbopack, static `/` and `/_not-found`).
- `corepack pnpm lint` — pass (after pinning TS 5.9.3 / ESLint 9.39.5).
- `corepack pnpm typecheck` — pass (strict + `noUncheckedIndexedAccess`).
- `corepack pnpm test` — pass (1/1 Vitest unit test).
- `corepack pnpm format:check` — pass.
- `corepack pnpm peers check` — pass (no peer issues after ESLint 9 pin).
- Runtime smoke: `pnpm start` served `http://127.0.0.1:3000` → HTTP 200, heading present; server stopped after check.
- **Not run:** Playwright browsers not installed; e2e suite deferred to a later task with browser install.
**Outstanding:** OD-01…OD-10; no backend yet, so all real API flows remain unverified; chain browser install + real API integration when backend exists.
**Next task:** F1 — API contract (`docs/api/openapi.yaml`), generated types, typed client, dev-only MSW. **Gate: approve D-020/D-021 before starting.**

## 2026-11-28 — F1: API contract, typed client & dev mocks
**Completed:** provisional v1 OpenAPI contract; generated TS types; typed same-origin fetch client (uniform error mapping, `request_id`, Zod body parse, timeout); SSE parser; TanStack Query provider/keys/queries; dev-only MSW handlers and fixtures (off by default, visible banner, unreachable in production); D-020/D-021 accepted; ARCHITECTURE §5/§14/§19 updated with contract location.
**Files:** `docs/api/openapi.yaml`, `frontend/src/lib/api/{generated.ts,client.ts,schemas.ts,queries.ts,query-keys.ts,query-client.ts,stream.ts,types.ts}`, `frontend/src/mocks/{browser.ts,config.ts,provider.tsx,fixtures.ts,handlers/*}`, `frontend/src/components/dev/mock-banner.tsx`, `frontend/src/app/providers.tsx`, `frontend/{next.config.ts,eslint.config.mjs,.prettierignore,playwright.config.ts,e2e/mock-mode.spec.ts}`, `frontend/public/mockServiceWorker.js`, `AGENTS.md` (generated by Next dev), `ARCHITECTURE.md`, `DECISIONS.md`, `TRACEABILITY.md`, `README.md`.
**Tests performed (results):**
- `corepack pnpm generate:api-types` — pass (openapi-typescript 7.13.0).
- `corepack pnpm lint` — pass.
- `corepack pnpm typecheck` — pass (strict, no `any`).
- `corepack pnpm test` — pass (14/14: utils, client incl. timeout, SSE parser, query keys).
- `corepack pnpm format:check` — pass.
- `corepack pnpm build` — pass (production bundle contains no mock banner even with `NEXT_PUBLIC_API_MOCKING=true` at build time).
- Playwright Chromium installed; `NEXT_PUBLIC_API_MOCKING=true corepack pnpm test:e2e` — pass (2/2); `NEXT_PUBLIC_API_MOCKING=false corepack pnpm test:e2e` — pass (2/2).
- Runtime debug: mock mode served `GET /api/v1/auth/me` from the service worker with the fixture user; mock upload fixture stays `VALIDATING` (no fake success).
**Fixes made during F1:** added `allowedDevOrigins: ["127.0.0.1"]` (Next 16 otherwise blocks the dev HMR client, preventing hydration under Playwright); aliased `msw/browser` for Turbopack SSR resolution; memoized worker start so React Strict Mode's double effect does not call MSW v3 `start()` twice; gave the banner an `aria-label` so role-based queries resolve; moved the mock API assertion into `page.evaluate` because Playwright's API context bypasses service workers.
**Outstanding:** OD-01…OD-10; backend does not exist yet, so all real API calls still fail without mock mode; no component/feature screens yet; real integration/eval deferred to backend phases.
**Next task:** F2 — design system & app shells. **Awaiting approval.**

## 2026-11-28 — F2: Design system & app shells
**Completed:** semantic token palette (light/dark, radius, typography); `next/font` Inter; `next-themes` with hydration-safe toggle; Radix+CVA primitives (button, card, input, textarea, label, select, dialog, dropdown-menu, table, badge, skeleton, tabs, toast, separator, tooltip); app shell/sidebar/topbar/page-header/states; root `not-found.tsx` and `error.tsx`; `/design-system` catalogue; D-024/D-025 accepted; ARCHITECTURE §5/§19 updated.
**Files:** `frontend/src/app/{globals.css,layout.tsx,providers.tsx,page.tsx,not-found.tsx,error.tsx,design-system/page.tsx}`, `frontend/src/components/{providers/theme-provider.tsx,dev/component-catalogue.tsx,layout/*,ui/*}`, `frontend/src/hooks/use-mounted.ts`, `frontend/e2e/{accessibility.spec.ts,responsive.spec.ts}`, `frontend/package.json`, `pnpm-lock.yaml`, `DECISIONS.md`, `ARCHITECTURE.md`, `TRACEABILITY.md`.
**Tests performed (results):**
- `corepack pnpm add --save-exact ...` — pass; all new versions pinned; `corepack pnpm peers check` — pass.
- `corepack pnpm lint` — pass (after replacing synchronous `setState` in `useMounted` with `useSyncExternalStore`).
- `corepack pnpm typecheck` — pass (strict).
- `corepack pnpm test` — pass (20/20: F1 14 + button/badge/states 6).
- `corepack pnpm format:check` — pass.
- `corepack pnpm build` — pass (`/`, `/design-system`, `/_not-found` static).
- `NEXT_PUBLIC_API_MOCKING=false corepack pnpm test:e2e` — pass (7/7 at the F2 gate: axe on `/` and `/design-system`, responsive 375/768/1280, smoke, mock-off banner check).
**Fixes made during F2:** darkened `--success`/`--warning` light-mode tokens and changed `CardTitle` from `h3` to `h2` after axe reported contrast and heading-order violations; set Playwright to one local worker with 60s test / 120s webServer timeouts because parallel dev-server compilation on the slow D: filesystem caused intermittent timeouts.
**Outstanding:** product screens still absent; backend still absent; real auth/API flows unverified.
**Next task:** F3 — authentication flows. **Awaiting approval.**

## 2026-11-28 — F3: Authentication flows
**Completed:** RHF+Zod login/register forms in `(auth)` route group; generic auth error mapping (no server messages/user enumeration); safe `next` redirect validation; `me` session hook with session status and cookie logout; `NEXT_PUBLIC_REGISTRATION_ENABLED` config gate (D-022 accepted); Next 16 `src/proxy.ts` UX-only guards (D-026 accepted); axe/responsive coverage extended to `/login` indirectly via the auth E2E suite.
**Files:** `frontend/src/app/(auth)/{layout.tsx,login/page.tsx,register/page.tsx}`, `frontend/src/features/auth/{api.ts,schemas.ts,errors.ts,redirect.ts,login-form.tsx,register-form.tsx,logout-button.tsx,session-status.tsx}`, `frontend/src/hooks/use-session.ts`, `frontend/src/proxy.ts`, `frontend/src/app/page.tsx`, `frontend/src/components/layout/topbar.tsx`, `frontend/e2e/auth.spec.ts`, `frontend/src/features/auth/*.test.ts*`, `frontend/.env.example`, `docs/FRONTEND_FIRST_PLAN.md`, `DECISIONS.md`, `ARCHITECTURE.md`, `TRACEABILITY.md`, `README.md`.
**Tests performed (results):**
- `corepack pnpm lint` — pass.
- `corepack pnpm typecheck` — pass (strict, no `any`).
- `corepack pnpm test` — pass (26/26: F1 14, F2 6, F3 6).
- `corepack pnpm format:check` — pass.
- `corepack pnpm peers check` — pass.
- `corepack pnpm build` — pass (`/`, `/design-system`, `/login`, `/register`, `/_not-found` static; Proxy listed).
- `NEXT_PUBLIC_API_MOCKING=true corepack pnpm test:e2e` — pass (11/11).
- `NEXT_PUBLIC_API_MOCKING=false corepack pnpm test:e2e` — pass (9 passed, 2 mock-gated skipped); expected `ECONNREFUSED 127.0.0.1:8000` messages occur because no backend exists yet.
**Fixes made during F3:** used the non-deprecated Next 16 `proxy.ts` convention; waited for the main landmark before axe analysis because MSW readiness delays child rendering; forced one local Playwright worker to avoid slow-filesystem compilation races.
**Known issue:** Playwright `reuseExistingServer` will reuse a dev server started with a different `NEXT_PUBLIC_API_MOCKING` value; stop any process listening on port 3000 before switching modes. The dev server's shutdown prints an `[ELIFECYCLE] ... exit code 1` after a successful suite; test results remain green.
**Outstanding:** OD-01…OD-10; backend does not exist, so real cookie auth and authorization matrices remain unverified; F4–F7 not started.
**Next task:** F4 — user app + chat (SSE, citations, public chat). **Awaiting approval.**

## 2026-11-28 — F4: User app + chat
**Completed:** dashboard and authenticated chat under `(app)`; grounded chat UI with collapsible conversation sidebar, create/rename/delete, message/source snapshots, citation chips, copy answer, evidence badge, streaming tokens with abort/stop, and loading/empty/error/partial states; SSE client and validated chat mutations under `src/lib/api`; config-gated `/public/chat` with in-memory session-scoped transcript; stateful dev-only chat fixtures; D-027/D-028/D-029 accepted; ARCHITECTURE §5, FRONTEND_FIRST_PLAN, TRACEABILITY, README and DECISIONS updated.
**Files:** `frontend/src/app/(app)/{layout.tsx,dashboard/page.tsx,chat/page.tsx,loading.tsx,error.tsx}`, `frontend/src/app/(public)/{layout.tsx,public/chat/page.tsx,public/chat/loading.tsx}`, `frontend/src/features/chat/*`, `frontend/src/lib/api/{schemas.ts,types.ts,stream.ts,mutations.ts,queries.ts,generated.ts}`, `frontend/src/mocks/handlers/{auth.ts,chat.ts}`, `frontend/src/lib/config.ts`, `frontend/src/app/page.tsx`, `frontend/src/components/layout/workspace-nav.tsx`, `frontend/.env.example`, `frontend/playwright.config.ts`, `frontend/e2e/{chat.spec.ts,public-chat.spec.ts}`, `frontend/src/features/chat/*.test.ts*`, `frontend/src/lib/api/stream.test.ts`, docs/tracking files.
**Tests performed (results):**
- `corepack pnpm lint` — pass.
- `corepack pnpm typecheck` — pass (strict, no `any`).
- `corepack pnpm test` — pass (44/44: F1 14, F2 6, F3 6, F4 18).
- `corepack pnpm format:check` — pass.
- `corepack pnpm peers check` — pass.
- `corepack pnpm build` — pass (`/chat`, `/dashboard`, `/public/chat` static; Proxy listed).
- `NEXT_PUBLIC_API_MOCKING=true corepack pnpm test:e2e` — pass (19 passed, 1 mock-gated skip).
- `NEXT_PUBLIC_API_MOCKING=false corepack pnpm test:e2e` — pass (11 passed, 9 mock-gated skips); expected `ECONNREFUSED 127.0.0.1:8000` messages occur because no backend exists yet.
**Fixes made during F4:** mirrored dev-only auth/public-session cookies for the UX-only proxy; replaced the dynamic mock messages route with a regex handler; made mock SSE delivery deterministic and persisted the fixture answer only when the `done` event is emitted; kept live streamed messages visible after `onDone`; gave copy/status controls stable accessible names; raised Playwright's dev-server timeout for this filesystem.
**Known issue:** Playwright `reuseExistingServer` will reuse a dev server started with a different `NEXT_PUBLIC_API_MOCKING` value; stop any process listening on port 3000 before switching modes. Real cookie auth, owner-scoped persistence, public-session security, rate limits and grounding remain unverified without the backend.
**Outstanding:** OD-01…OD-10; backend does not exist yet; F5–F7 not started.
**Next task:** F5 — admin core (dashboard, KBs, documents, duplicates). **Awaiting approval — do not start.**

## 2026-11-28 — F5: Admin core
**Completed:** `(admin)` shell with dashboard stats and recent activity; KB CRUD with access-level badges; document library with filters/pagination, drag-drop upload, client-side size/type validation, per-document detail with versions/jobs/extraction, reprocess/retry and inbox scan; duplicate queue with approve/reject and a contract-honest history view; typed admin mutations/queries/query keys; representative dev-only fixtures and stateful handlers; D-030 recorded for the status/history contract limits.
**Files:** `frontend/src/app/(admin)/{layout.tsx,error.tsx,loading.tsx,admin/*}`, `frontend/src/components/layout/admin-nav.tsx`, `frontend/src/features/{admin,knowledge-bases,documents,duplicates}/*`, `frontend/src/lib/api/{mutations.ts,queries.ts,query-keys.ts,types.ts}`, `frontend/src/lib/config.ts`, `frontend/src/mocks/fixtures.ts`, `frontend/src/mocks/handlers/catalog.ts`, `frontend/e2e/admin.spec.ts`, `frontend/.env.example`, `docs/FRONTEND_FIRST_PLAN.md`, `ARCHITECTURE.md`, `DECISIONS.md`, `TRACEABILITY.md`, `README.md`.
**Tests performed (results):**
- `corepack pnpm lint` — pass.
- `corepack pnpm typecheck` — pass (strict, no `any`).
- `corepack pnpm test` — pass (60/60: F1 14, F2 6, F3 6, F4 18, F5 16).
- `corepack pnpm format:check` — pass.
- `corepack pnpm peers check` — pass.
- `corepack pnpm build` — pass (13 routes including `/admin`, `/admin/knowledge-bases`, `/admin/documents`, `/admin/duplicates`, `/admin/documents/[doc_id]`; Proxy listed).
- `NEXT_PUBLIC_API_MOCKING=true corepack pnpm test:e2e` — pass (27/27, including admin guard, KB CRUD, upload processing state, document detail, duplicate decision/history and axe).
- `NEXT_PUBLIC_API_MOCKING=false corepack pnpm test:e2e` — pass (12 passed, 15 mock-gated skips); expected `ECONNREFUSED 127.0.0.1:8000` messages occur because no backend exists yet.
**Fixes made during F5:** used MSW colon path parameters for ID routes; removed effect-driven form resets by keying dialogs per target; corrected Zod v4 `instanceof` options and query-filter index signatures; fixed admin dashboard E2E to target the activity heading.
**Known issue:** the provisional contract has no per-decision history endpoint, so the history view shows the authoritative current status plus audit events and states that limitation (D-030). Real auth/authz, persistence, rate limits, ingestion processing and grounding remain unverified without the backend. Playwright `reuseExistingServer` still requires stopping any process on port 3000 before changing `NEXT_PUBLIC_API_MOCKING`.
**Outstanding:** OD-01…OD-10; backend does not exist yet; F6–F7 not started.
**Next task:** F6 — admin management & integration info. **Awaiting approval — do not start.**

## 2026-11-28 — B1: Backend foundation
**Completed:** uv-managed Python 3.12 backend with committed `uv.lock`; single env-driven `Settings`; structured JSON logging with bound request IDs; central error handlers returning the contract `{"error":{"code","message","request_id"}}` shape; SQLAlchemy models for all §11 tables; hand-reviewed Alembic initial migration (pgvector extension, config-derived vector dim, deferred circular FK, HNSW cosine index); ops `/health` + `/ready` service checking DB, Redis, embedding dimension and LLM reachability; local git-ignored `.env` with generated secrets; D-031…D-034 recorded (frontend-first sequence, backend deps/licences, Ollama qwen3:8b, planned website sources).
**Files:** `backend/{pyproject.toml,.python-version,alembic.ini,uv.lock}`, `backend/src/app/{main.py,api/*,core/*,db/*,schemas/ops.py,services/ops.py}`, `backend/src/rag/domain/{errors.py,__init__.py}`, `backend/migrations/{env.py,script.py.mako,versions/798f270bec6d_initial_schema.py}`, `backend/tests/{conftest.py,unit/*,api/*,integration/*}`, `.env.example`, `.gitignore`, `DECISIONS.md`, `PRD.md`, `ARCHITECTURE.md`, `TRACEABILITY.md`, `README.md`.
**Tests performed (results):**
- `uv sync` + `uv lock` — pass (Python 3.12.16 installed project-locally under `backend/.uv-python`; `uv.lock` committed).
- `uv run ruff check` and `uv run ruff format --check` — pass (36 files).
- `uv run mypy` — pass (strict, `rag` boundary).
- `uv run pytest` — pass (12/12: 5 unit, 4 API, 3 integration with real Postgres+Redis and mocked LLM).
- `uv run alembic downgrade base` → `upgrade head` → `check` — pass; `No new upgrade operations detected`.
- Runtime smoke: `uvicorn app.main:app` on 127.0.0.1:8000 → `/health` 200 `{"status":"ok"}` with `X-Request-ID`; `/ready` 200 `{"status":"ready"}` with all four checks `ok` (real Ollama `/v1/models`); missing route → 404 with the uniform error body and request ID. Server stopped after check.
**Fixes made during B1:** added configurable `POSTGRES_CONNECT_TIMEOUT_SEC` (default 5) to both the app engine and Alembic after `psycopg` hung indefinitely resolving `localhost` on Windows; removed a UNIQUE constraint identical to `api_client_kbs` primary key (PostgreSQL silently drops it, causing permanent autogenerate drift) and excluded the hand-written HNSW index from autogenerate via `include_object`.
**Known issue:** `TestClient` emits a Starlette `httpx` deprecation warning with the resolved FastAPI/httpx versions; it is non-fatal and not part of the app error surface. Website extraction (FR-WEB-01…03, D-034) and all backend product endpoints remain unimplemented.
**Outstanding:** OD-01…OD-10; B2–B6 (auth, ingestion, PDF/OCR, dedupe, retrieval/chat) and F6/F7 not started.
**Next task:** B2 — upload/lifecycle and auth contract endpoints. **Awaiting approval — do not start.**

## 2026-11-28 — B2: Auth, catalog, upload lifecycle, duplicates and admin API
**Completed:** all 19 B2 paths from the provisional contract are implemented and registered under `/api/v1`: registration/login/logout/me with httpOnly access+refresh cookies, KB CRUD with SQL-level visibility, document list/detail/versions/jobs plus 202 upload, inbox scan, reprocess, retry, duplicate listing and append-only decisions, admin stats/users/audit logs. Framework-free domain layer adds lifecycle transitions, filename/PDF helpers and upload validation; ports add a SHA-256 `LocalFileStore` with `*.part` staging and `os.replace`; services add auth, access context, catalog, document lifecycle, duplicates and admin aggregates. Rate limiting is Redis-backed and fails closed; same-origin checking covers every unsafe `/api/v1` request and security headers are set on all responses. No admin is bootstrapped by registration — `python -m app.cli create-admin` prompts and `create-kb` provisions the configured inbox KB. D-035…D-037 recorded.
**Files:** `backend/src/app/api/{deps.py,v1/{auth,knowledge_bases,documents,duplicates,admin,router}.py}`, `backend/src/app/cli.py`, `backend/src/app/core/{config.py,rate_limit.py,security.py}`, `backend/src/app/schemas/{auth,catalog,documents,duplicates,admin}.py`, `backend/src/app/services/{access,auth,audit,catalog,documents,document_actions,document_lifecycle,duplicates,admin}.py`, `backend/src/rag/domain/{enums,errors,files,lifecycle}.py`, `backend/src/rag/ports/file_store.py`, `backend/src/rag/services/ingestion.py`, `backend/tests/conftest.py`, `backend/tests/{api,unit}/*`, `backend/pyproject.toml`, `backend/uv.lock`, `.env.example`, docs/tracking files.
**Tests performed (results):**
- `uv sync` — pass (adds `email-validator` 2.4.0; lockfile refreshed).
- `uv run ruff check` and `uv run ruff format --check` — pass (70 files).
- `uv run mypy` — pass (strict, `rag` boundary).
- `uv run pytest` — pass (36/36: 12 B1 + 24 B2, including real Postgres rollback-per-test, anon/user/admin authz matrix, upload validation, lifecycle transitions, dedupe decisions, upload rate limit, security headers and file-store atomicity).
- `uv run alembic downgrade base` → `upgrade head` → `check` — pass; no schema drift (B2 adds no migration).
- Runtime smoke: `uvicorn app.main:app` on 127.0.0.1:8077 → `/health` 200, `/ready` 200 (real Ollama), register → `me` 200, cross-origin logout 403, `/openapi.json` 21 paths. Smoke user removed from the local DB afterwards.
- CLI smoke: `create-admin` and `create-kb` both succeed; test records removed.
**Fixes made during B2:** moved fixture truncation inside the TestClient lifespan (`session_factory` is created by `lifespan`); corrected `sanitize_filename` so an existing `.pdf` suffix was not appended twice (found by unit test); replaced unsupported `model_validate(..., update=...)` with `model_validate(...).model_copy(update=...)`; made `document_count` a defaulted computed field so ORM objects validate; added a default to the rate-limiter test double; moved same-origin enforcement to the v1 router so unauthenticated auth endpoints are covered too; renamed the CLI log field `name` → `kb_name` (`LogRecord` reserves `name`); added the missing NFR-SEC-04 security-header middleware after traceability review; duplicate decisions now use compare-and-set so concurrent approvals cannot both succeed.
**Known issue:** the provisional contract has no `/api/v1/auth/refresh` path, so refresh tokens are hashed/stored and revoked on logout but are not yet exchanged for fresh access tokens; access tokens expire after 15 minutes and the user must sign in again. D-012's "rotating refresh" remains only partially realised until the contract is extended. No processing workers exist yet, so `DISCOVERED`/`PENDING` states never advance in B2 by design (D-037). `email-validator` rejects reserved `.test` domains, so tests use `example.com`. The non-fatal Starlette `httpx` deprecation warning from B1 persists.
**Outstanding:** OD-01…OD-10; B3–B6 (PDF/OCR, dedupe, retrieval/chat), refresh-rotation contract extension, and F6/F7 not started.
**Next task (at that gate):** B3 — PDF extraction + OCR. **Approved on 2026-11-28; implemented below.**

## 2026-11-28 — Pre-B3 validation and local source inventory
**Completed:** revalidated Phase 0/B1/B2 before writing any B3 code. Confirmed Compose infra, backend static checks, migration state, full pytest suite, real-service `/ready`, frontend unit/static checks, and a clean local data reconciliation. Added a repo-local source memory at `docs/LOCAL_SOURCE_INVENTORY.md` recording that there are currently **zero** PDF originals/versions/candidates and **zero** scraped website captures; the two requested website URLs are recorded as `PLANNED_NOT_SCRAPED` with permission checks outstanding. D-038 records the inventory and reserved website-capture layout. Corrected ARCHITECTURE §7, which still described originals as `processed/<sha>.pdf` instead of the actual `data/documents/<sha[:2]>/<sha>.pdf`.
**Files:** `docs/LOCAL_SOURCE_INVENTORY.md`, `README.md`, `ARCHITECTURE.md`, `DECISIONS.md`, `TRACEABILITY.md`, `DEVELOPMENT_LOG.md`, `docs/FRONTEND_FIRST_PLAN.md`.
**Tests performed (results):**
- `docker compose config --quiet` — pass; `docker compose ps` — postgres and redis `healthy`.
- `uv lock --check`, `uv run ruff check src tests migrations`, `uv run ruff format --check src tests migrations`, `uv run mypy`, `uv run alembic check` — pass.
- `uv run pytest -q` — pass (36/36; only the known Starlette/httpx deprecation warning).
- Runtime smoke (B2 gate, repeated here for the pre-B3 record): `/health` 200, `/ready` 200 with real Ollama `/v1/models`, 21 OpenAPI paths, cross-origin 403, security headers present; smoke records deleted.
- CLI smoke: `create-admin` and `create-kb` succeed; test records deleted.
- Frontend: `corepack pnpm lint`, `typecheck`, `format:check`, `test`, `build` — all pass (60/60 Vitest; production build emits static `/`, `/dashboard`, `/design-system`, `/login`, `/public/chat`, `/register`). Playwright results from F5 remain valid; no frontend source changed in this task.
- Data/DB inventory: 0 knowledge bases, users, API clients, documents, versions, duplicate candidates and decisions; `data/` contains only `.gitkeep` placeholders. No `*.part` staging files.
**Fixes made during validation:** corrected the stale storage-path documentation in ARCHITECTURE §7 and the stale `docs/FRONTEND_FIRST_PLAN.md` status line; added B0 to TRACEABILITY and linked the local inventory from README. No runtime code changed.
**Known issue:** Mermaid diagrams and Playwright/browser rendering were not re-run in this validation pass; no frontend or API code changed since their last green run. Website scraping remains unimplemented and permission-gated (D-034/D-038). The refresh-rotation gap and Starlette warning from B2 persist.
**Outstanding:** OD-01…OD-10; B3–B6, refresh-rotation contract extension, website-source policy, and F6/F7 not started.
**Next task (at that gate):** B3 — PDF extraction + OCR. **Approved on 2026-11-28; implemented below.**

## 2026-11-28 — B3: PDF extraction, OCR and normalization
**Completed:** implemented the approved B3 package. Framework-free value objects (`ExtractionConfig`, `NativePage`, `OcrPage`, `OcrResult`, `SourcePage`, `NormalizedPage`/`NormalizedDocument`) and ports (`PdfExtractor`, `OcrEngine`, `ProcessingQueue`) keep `rag` independent of FastAPI/Celery (D-040). `PyMuPdfExtractor` classifies pages from config thresholds (chars/page, replacement chars, alnum ratio, image coverage); `OcrmypdfEngine` copies only flagged pages into a subset, OCRs them and maps text back to original page numbers; `rag.normalization` writes deterministic per-page/canonical/metadata artifacts. `app.services.ProcessingService` claims VALIDATE/EXTRACT/OCR/NORMALIZE jobs by compare-and-set, commits before every provider call, and leaves DEDUPE…INDEX pending. Upload/reprocess/retry/inbox-scan enqueue after commit. Migration `b612296c8fb0` records OCR language and timestamp on `page_extractions`. Retry now falls back to the latest version when `active_version_id` is unset, so first-upload failures are recoverable (D-041). D-039…D-041 recorded.
**Files:** `backend/src/rag/domain/{processing,errors}.py`, `backend/src/rag/ports/{__init__,ocr,pdf_extractor,task_queue}.py`, `backend/src/rag/{extraction,ocr,normalization}/*`, `backend/src/rag/services/processing.py`, `backend/src/app/services/{processing,processing_state,processing_store,artifact_paths,document_actions,documents}.py`, `backend/src/app/api/deps.py`, `backend/src/app/main.py`, `backend/src/app/workers/*`, `backend/src/app/core/{config,errors}.py`, `backend/src/app/db/models/catalog.py`, `backend/migrations/versions/b612296c8fb0_*`, `backend/tests/fixtures/{__init__,generate}.py`, `backend/tests/{conftest.py,unit/*,integration/*}`, `backend/pyproject.toml`, `backend/uv.lock`, `.env.example` and all tracking docs.
**Tests performed (results):**
- `uv run ruff check` / `ruff format --check` — pass (100 files).
- `uv run mypy` — strict pass on `src/rag` (22 files); PyMuPDF's incomplete annotations use targeted `type: ignore[no-untyped-call]` comments with reason notes.
- `uv run --group dev pytest -q` — pass (51/51: 12 B1 + 24 B2 + 15 B3). B3 uses generated digital/scanned/mixed/empty/encrypted/corrupt PDFs and a FakeOcrEngine; the mixed test queries the DB from inside the OCR call to prove no transaction is held. Two real OCR tests run against installed Tesseract 5.5.3 and Ghostscript 10.8.0 (no skips).
- `uv run alembic upgrade head` → `alembic check` — pass; current revision `b612296c8fb0` (head).
- Worker import smoke: `processing.run_step` is registered and `broker_url` resolves to local Redis.
- Real OCR smoke on the scanned fixture: engine `ocrmypdf+tesseract` 16.13.0 returned `SCANNED MEMO 98765` with no warnings; mixed PDF returned only page 2 text.
- Runtime smoke: `uvicorn app.main:app` on 127.0.0.1:8078 → `/health` 200, `/ready` 200 with real Ollama `/v1/models`, `/openapi.json` 200 with 21 paths; `docker compose config --quiet` passes.
**Fixes made during B3:** corrected EXTRACT's claimed expected status from `VALIDATING` to `EXTRACTING`; added `OCR_PROCESSING` as the actual claimed state so the documented state machine is honoured; made `fail_step` accept an already-SUCCEEDED job so a failed enqueue cannot mask the original error; removed the unreachable `fail_after_completion` path; fixed first-upload retry (`active_version_id` is null until INDEXED); fixed an import of `ExtractionArtifact` from the wrong module; added the char-distribution threshold required by FR-EXT-02.
**Known issue:** explicit heading/table structure detection is deferred, so FR-NRM-01 stays partial (no structural markers are invented). Dedicated OCR/index Celery queues, beat inbox scans and the stuck-version sweeper remain planned (§15). PyMuPDF's AGPL/commercial licence still blocks commercial distribution until D-018/OD-10 is resolved. The non-fatal Starlette/httpx deprecation warning persists. Tesseract and Ghostscript were installed locally for the real OCR tests; deployment images must include them.
**Outstanding:** OD-01…OD-10; B4–B6, refresh-rotation contract extension, website-source policy, F6/F7 and the deferred normalization structure work.
**Next task:** B4 — duplicate detection. **Approved on 2026-11-28; implemented below.**

## 2026-11-28 — B4: duplicate detection and review
**Completed:** implemented the approved B4 package. Framework-free `rag.dedupe` computes a case-folded/whitespace-collapsed SHA-256 fingerprint, deterministic 5-word-shingle MinHash signatures and Jaccard estimates; `rag.services.detect_duplicates` compares one normalized version with caller-supplied candidates and returns the strongest match per matched version (L1 > L2 > L3). `app.services.dedupe_store` selects candidates **in SQL** from other non-rejected/non-failed versions in the same KB and persists the signature plus only new candidates. `ProcessingService` now runs `DEDUPE` after `NORMALIZE`, moving the version to `REVIEW_REQUIRED` on any hit and to `APPROVED` otherwise; `text_sha256` now stores the B4 content fingerprint. `DuplicateService.decide` finalizes the source once all its candidates are decided: any rejection → `REJECTED`, otherwise → `APPROVED`. D-042/D-043 recorded. No schema migration or new dependency was needed.
**Files:** `backend/src/rag/domain/dedupe.py`, `backend/src/rag/dedupe/*`, `backend/src/rag/services/{dedupe,__init__}.py`, `backend/src/app/services/{dedupe_store,processing,processing_state,artifact_paths,duplicates}.py`, `backend/src/app/core/config.py`, `backend/tests/fixtures/generate.py`, `backend/tests/unit/test_b4_dedupe.py`, `backend/tests/integration/{b4_support,test_b4_orchestration,test_b4_review}.py` and all tracking docs.
**Tests performed (results):**
- `uv run ruff check` / `ruff format --check` — pass (110 files).
- `uv run mypy` — strict pass on `src/rag` (27 files).
- `uv run --group dev pytest -q` — pass (65/65: 12 B1 + 24 B2 + 15 B3 + 14 B4). B4 uses four new deterministic PDF fixtures for exact, renamed-bytes, near-duplicate and same-topic cases, plus KB-isolation, multi-candidate review, append-only history and failed-step retry tests.
- `uv run alembic check` — pass; current revision remains `b612296c8fb0` (head). The existing JSON `minhash` column is reused, so no migration was generated.
- Runtime unchanged: no new API path; B4 reuses the 21 registered paths and the existing Celery `processing` queue.
**Fixes made during B4:** an initial test expected the first of two identical files to stay approved although both were already in the KB — corrected to process the first before uploading the second, matching the real sequential flow. Review finalization initially missed the newest decision because sessions are created with `autoflush=False`; an explicit `flush()` now makes the decision visible to the finalization query. The 351-line integration test was split into a shared support module and two focused test files to respect the <300-line rule. A final orchestration check found that `NORMALIZE` did not enqueue `DEDUPE`; the worker chain would have stopped at `DUPLICATE_CHECK`, so the enqueue was added and covered by an integration assertion.
**Known issue:** L1 is evaluated at `DEDUPE` rather than at intake (the SHA is still captured at intake and immutable). MinHash is stored as a JSON integer array rather than the `bytea` originally sketched in ARCHITECTURE §9; the architecture text now reflects the applied B1 schema (D-042). Revisions of the same policy are flagged for review as intended; explicit heading/table structure detection, dedicated OCR/index queues, refresh rotation and PyMuPDF's licence question remain open.
**Outstanding:** OD-01…OD-10; B5–B6, refresh-rotation contract extension, website-source policy, F6/F7 and the deferred normalization structure work.
**Next task:** B5 — chunking. **Approved on 2026-11-28; baseline verified below, then implemented.**

## 2026-11-28 — Pre-B5 baseline verification
**Completed:** before starting B5, re-verified all previously approved work (Phase 0; F0–F5; B0–B4) and corrected stale documentation found by an independent read-only audit. Backend checks: `uv lock --check`, `ruff check`, `ruff format --check`, strict `mypy`, `uv run --group dev pytest -q` (65 passed), `alembic downgrade base` → `upgrade head` → `check`, TestClient `/health` 200, `/ready` 200 with live Ollama, 21 OpenAPI paths, Celery `processing.run_step` import, and `docker compose config --quiet`. Frontend checks: `pnpm lint`, `typecheck`, `vitest` (60/60), `format:check`, API type regeneration hash-stable, `next build`, Playwright mock-on (26 passed/1 skipped) and mock-off (12 passed/15 skipped, process exit 0). Documentation corrections removed stale B1/B3-only wording, updated D-020/D-034/D-042 references, FR-ING/FR-ADM traceability, and the frontend plan's next-task lines. No code behaviour changed during this verification pass.
**Known issue:** mock-off Playwright logs a noisy `[WebServer] [ELIFECYCLE] Command failed with exit code 1` during dev-server shutdown on Windows, but Playwright reports exit code 0 and all active tests pass; it is a teardown artifact, not a test failure. The historical Starlette/httpx deprecation warning, website-source policy, refresh rotation, dedicated queues, F6/F7 and licence questions remain open.
**Next task:** B5 — chunking. **In progress.**

## 2026-11-28 — B5: page-aware chunking
**Completed:** implemented the approved B5 package. Framework-free `rag.domain.chunking` adds `ChunkConfig`, `ChunkSource` and `Chunk`; `rag.chunking.splitter` recursively splits normalized pages on configured separators, packs segments with bounded overlap, trims boundaries and maps character offsets to exact `page_start/page_end` while assigning contiguous `seq`. `rag.services.chunk_version` is the public facade; `app.services.chunk_store` loads normalized page text and replaces one version's chunks atomically. `ProcessingService` now claims/runs `CHUNK` via compare-and-set, enqueues it on auto-approval and on a clean review sweep (including `DuplicateService.decide` after commit), and moves the document to `EMBEDDING` without enqueuing `EMBED` (B6 owns it). `CHUNK_SEPARATORS` is a pipe-separated ordered list where `\n` is a newline and `\s` is a space, avoiding dotenv ambiguity; no new dependency or migration. D-044 recorded.
**Files:** `backend/src/rag/domain/chunking.py`, `backend/src/rag/chunking/*`, `backend/src/rag/services/{chunking,__init__}.py`, `backend/src/app/core/config.py`, `backend/src/app/services/{chunk_store,processing,processing_state,duplicates}.py`, `backend/src/app/api/deps.py`, `backend/pyproject.toml`, `.env.example`, `backend/tests/unit/test_b5_chunking.py`, `backend/tests/integration/test_b5_chunking.py`, `backend/tests/eval/*` and all tracking docs.
**Tests performed (results):**
- `uv run ruff check` / `ruff format --check` — pass (119 files).
- `uv run mypy` — strict pass on `src/rag` (31 files).
- `uv run --group dev pytest -q` — pass (79/79: 12 B1 + 24 B2 + 15 B3 + 14 B4 + 14 B5).
- `uv run --group dev pytest -q -m eval` — pass (1/1; three deterministic chunking cases: single page, two-page hand-off, empty page skipped). This is the chunking eval required by AGENTS §10; retrieval hit@k/MRR/no-answer eval remains B6/B7 (NFR-TST-02).
- `uv run alembic check` and `uv lock --check` — pass; head remains `b612296c8fb0`. No new API path; the 21 registered paths and Celery `processing.run_step` are unchanged.
**Fixes made during B5:** the first page-mapping test assumed both chunks started on different pages, but trailing overlap legitimately keeps both starts on page 1 — the test now asserts the cross-page `page_end` and adds a zero-overlap case for a page-2 start. The first retry integration run failed because `retry` re-enters `CHUNKING`, which was not in the claim's expected states; `CHUNK` now accepts `CHUNKING` alongside `APPROVED`/`FAILED`, matching the other retryable steps. Two B4 queue assertions were updated for the new `DEDUPE → CHUNK` enqueue. Final hardening rejects cross-version chunks in `persist_chunks`; a read-only documentation audit then corrected the local inventory's post-B5 snapshot label and no-scraping range, the `.env.example` decision citation and the D-034 range. The full suite was rerun after the hardening change.
**Chunking eval record (2026-11-28):** config size 90 / overlap 10 / separators `["\n\n", "\n", ". ", " "]`. Cases: `single-policy-page` → 3 chunks, pages {1}; `two-page-hand-off` → 4 chunks, pages {1,2}; `empty-page-skipped` → 1 chunk, page {2}. All assertions passed (size bound, contiguous sequence, page containment, marker coverage). No retrieval metrics are claimed because no vectors or LLM exist yet.
**Known issue:** B5 intentionally ends approved documents at `EMBEDDING` with no `EMBED` job queued; B6 must add that enqueue before documents can reach `INDEXED`. The historical Starlette/httpx warning, website-source policy, refresh rotation, dedicated queues, F6/F7 and licence questions remain open.
**Next task:** B6 — embeddings, vector store and retrieval. **Approved on 2026-11-29; baseline verified before implementation.**

## 2026-11-29 — B6: embeddings, indexing and filtered retrieval
**Completed:** implemented the approved B6 package. Framework-free `rag.domain.embedding`/`rag.domain.retrieval` add config-driven value objects; `rag.ports` adds `EmbeddingProvider` and `VectorStore`; `rag.embeddings.iter_embedded_batches` yields validated vectors in configured batches and `rag.retrieval.rank_candidates` applies threshold/top-k deterministically, both exported through `rag.services`. `app.services.embedding_provider` lazily loads the configured sentence-transformers model, applies configurable `query:`/`passage:` prefixes, validates model/dimension and retries only transient `ServiceUnavailableError` with tenacity jitter. `app.services.PgVectorStore` clears other-model vectors for a version, upserts only missing chunks per batch, and searches with SQL filters for allowed KBs, current model, `INDEXED` status and `documents.active_version_id`; `hnsw.ef_search` is set per transaction. `CHUNK` now enqueues `EMBED`; `EMBED` enqueues `INDEX`; `INDEX` verifies chunk/embedding counts before setting `INDEXED` and switching the active pointer. A failed `INDEX` retries through `EMBED`, and retry recreates consumed downstream jobs. No LLM call or API route was added (D-045/D-046/D-047).
**Files:** `backend/src/rag/{domain/embedding.py,domain/retrieval.py,embeddings/*,retrieval/*,ports/embedding.py,ports/vector_store.py,services/embedding.py,services/retrieval.py,services/__init__.py}`, `backend/src/app/{core/config.py,main.py,api/deps.py,services/embedding_provider.py,services/vector_store.py,services/retrieval.py,services/processing.py,services/processing_state.py,services/document_actions.py,workers/providers.py}`, `backend/{pyproject.toml,uv.lock}`, `.env.example`, `backend/tests/{b6_support.py,unit/test_b6_*.py,integration/test_b6_*.py,eval/*}` and all tracking docs.
**Tests performed (results):**
- `uv lock --check`, `uv run ruff check`, `uv run ruff format --check`, `uv run mypy` — pass; strict mypy covers all 41 `rag` source files.
- `uv run --group dev pytest -q` — pass (98/98: 79 prior + 19 B6: 11 unit, 4 indexing integration, 3 retrieval integration, 1 eval).
- `uv run --group dev pytest -q -m eval` — pass (2/2: chunking and retrieval eval sets).
- `uv run alembic check` — pass; head remains `b612296c8fb0`, no migration added. TestClient route count remains 21; Celery `processing.run_step` import unchanged.
**Retrieval eval record (2026-11-29):** config top_k 3 / min_score 0.30 / ef_search 64 / context_max_chars 6000. Cases: `direct-hit` relevant chunk at rank 1 → hit@3 1, RR 1.0; `synonym-at-two` relevant chunk at rank 2 → hit@3 1, RR 0.5; `no-evidence` scores below threshold → empty result, correct no-answer. Aggregate over answerable cases: hit@3 1.0, MRR 0.75; no-answer accuracy 1/1. Deterministic fake vectors are used; real-model quality calibration remains OD-01/OD-08.
**Fixes made during B6:** the first adapter passed `passage:` prefixes twice (framework-free service and adapter); prefixes now live only in the provider, matching D-007. The retry audit found that a failed `INDEX` re-queued a check that could not repair missing embeddings, so it now retries through `EMBED`; retry also recreates consumed downstream jobs, otherwise the fresh `EMBED` had no pending `INDEX` job to hand off to. Full-vector atomic replacement was replaced with per-batch upserts so a second-batch failure leaves the first batch persisted and the retry only fills missing chunks. Formatting and strict zip checks were applied before the final full run.
**Verification note:** the first final full-suite run reported one non-reproducible teardown `OperationalError` (`server closed the connection unexpectedly`) in `test_unsupported_step_is_rejected`; all assertions passed, Docker reported both Postgres and Redis healthy, and an immediate full rerun was green (98/98). The eval-only rerun was also green (2/2). This is recorded rather than hidden; monitor for recurrence.
**Known issue:** a change to `EMBEDDING_MODEL`/`EMBEDDING_DIM` requires an explicit reprocess/re-embed of affected documents; no automatic fleet-wide model migration exists. The real embedding model is loaded lazily, so readiness verifies config vs column dimension and inference verifies actual model dimension on first use. Chat/LLM generation, prompt delimiting, citations, public sessions, API keys, refresh rotation, website sources, dedicated queues, PyMuPDF licence, F6/F7 and the historical Starlette/httpx warning remain open.
**Next task:** B7 — LLM/chat generation and grounded answers. **Awaiting approval.**

## 2026-11-29 — B7: grounded answers, streaming chat, public sessions and API keys
**Completed:** implemented the approved B7 package. Framework-free `rag.domain.answer`/`rag.domain.llm` add `AnswerConfig`, `AnswerSource`, `ChatTurn`, `EvidenceLevel`, `RagAnswer`, `RagEvent` and the `LlmProvider` port; `rag.prompts` holds versioned `answer-v1.txt`, `no-answer-v1.txt` and `rewrite-v1.txt`; `rag.answers.AnswerService` delimits trusted instructions, history and untrusted evidence, validates/strips citations and returns uncertainty without an LLM call when retrieval has no evidence. `app.services.llm_provider` is one config-driven OpenAI-compatible streaming adapter with pre-stream-only tenacity retries and no content logging. `ChatService.prepare` persists the user turn, optionally rewrites a follow-up, retrieves evidence and releases every DB session before generation; `stream` emits the D-028 SSE literals and persists `COMPLETE`/`INCOMPLETE` assistant turns on success, error or disconnect. Conversation/message, public-session, public-chat and API-client routers/services are owner- or grant-scoped in SQL; `pubsid` and API keys are hashed at rest and public transcripts stay process-local (D-048…D-051).
**Files:** `backend/src/rag/{domain/answer.py,domain/llm.py,answers/*,ports/llm.py,prompts/*,services/answer.py,services/__init__.py}`, `backend/src/app/{core/config.py,main.py,api/deps.py,api/v1/*,core/rate_limit.py,services/*,schemas/chat.py}` and `backend/tests/{b7_support.py,unit/test_b7_*.py,api/test_b7_chat.py,eval/*}` plus all tracking docs, `.env.example`, README and the provisional OpenAPI contract. No schema migration was added.
**Tests performed (results):**
- `uv lock --check`, `uv run ruff check src tests migrations`, `uv run ruff format --check src tests migrations`, `uv run mypy`, `uv run alembic check` — pass; migration head remains `b612296c8fb0`.
- `uv run pytest -q --tb=short --show-capture=no` — pass (116/116: 98 prior + 18 B7: 6 unit, 11 API, 1 answer eval).
- `uv run pytest -q -m eval --tb=short --show-capture=no` — pass (3/3: chunking, retrieval and grounded-answer eval sets).
- `uv run python -c ...` — 29 OpenAPI paths registered and Celery `processing.run_step` importable.
- Frontend `corepack pnpm lint`, `corepack pnpm typecheck`, `corepack pnpm test` — pass (60/60 vitest tests); no frontend code changed and generated types are unchanged because security metadata does not alter operation shapes.
**Answer eval record (2026-11-29):** config `RAG_PROMPT_VERSION=v1`, context 2000 chars, 4 history turns, `temperature=0.1`, `max_tokens=100`. Cases: `grounded-citation` → `GROUNDED`, one LLM call, valid citation retained; `no-evidence` → `NO_EVIDENCE`, zero LLM calls; `invalid-citation` → invented label stripped and `UNCERTAIN`; `injection-in-evidence` → document text stays inside `<evidence>` delimiters and the answer remains grounded; `followup-rewrite` → history rewrites the standalone question before retrieval/generation. Thresholds recorded in D-051. Deterministic fake LLM streams are used; real `qwen3:8b`/cloud quality calibration remains OD-01/OD-02/OD-08.
**Fixes made during B7:** restored the missing `AnswerService` facade alias; framed Pydantic SSE events as wire strings instead of yielding objects; mapped Pydantic computed fields into chat read schemas; replaced `session.scalar(session.query(...))` with SQLAlchemy 2 scalar selects; made per-conversation message timestamps monotonic so random UUIDs cannot reorder a turn; fed the rewritten standalone question into retrieval and generation; added an explicit stream timeout to the LLM adapter; rate-limited public-session creation; and handled `GeneratorExit` so a disconnected stream persists an incomplete assistant message instead of leaving no assistant turn. The provisional contract now declares `CookieAuth`, `PublicSession` and `ApiKeyAuth`.
**Known issue / deferred:** public transcripts remain process-local for the active session only (D-029) and are lost on restart. Refresh rotation/reuse detection (D-036), website sources (post-B7; D-034), dedicated queues, PyMuPDF licence (D-018), F6/F7 frontend hardening, real-model eval calibration and the historical Starlette/httpx warning remain open. No real PDF has been ingested locally; B1–B7 verification used generated fixtures, real Postgres/pgvector and swappable fake providers.
**Gate status:** B7 implementation and internal checks were green and the gate was accepted by the user on 2026-11-29. No commit or push has been performed. Next approved task is live-chat end-to-end verification only (D-052).

## 2026-11-29 — Read-only audit correction: documentation and verification status
**Found:** README and `docs/FRONTEND_FIRST_PLAN.md` still said B7 awaited approval and named B7 as the next task; Compose status was described ambiguously; `TRACEABILITY.md` had an outdated 21-path OpenAPI claim and marked some acceptance criteria complete without a named test covering the full criterion. Read-only verification used document/config inspection plus the exact checks listed below; no live browser E2E was run and D-052 was not executed.

**Corrected:** README now states B7 implemented/accepted, D-052 as the next approved live-chat-only task (not complete), F6/F7 deferred, open refresh rotation/website ingestion/dedicated queues/PyMuPDF licensing/real-model calibration, and that the project is not MVP-complete. The frontend plan now marks F0–F5 and B1–B7 complete, removes stale B7-approval language, and keeps D-052 active. Compose documentation in README, ARCHITECTURE and the Compose file header now states only PostgreSQL+pgvector, Redis and optional Ollama exist; API, migration, worker, beat and frontend services remain unimplemented. Traceability keeps FR-UI-03 partial with named passing F4/B7 SSE/persistence tests, updates FR-API-01 to `test_b7_contract_paths_are_registered` (29 paths), and downgrades AC-09/AC-12/AC-13 to partial because cross-session, logout/login and public/API-key limit verification lacks named passing tests; the failing grounded success-path test is recorded rather than cited as support. AC-01/AC-04/AC-06/AC-14, NFR-TST-01/NFR-TST-02/NFR-PRF-01, FR-ADM-01/02/03, FR-UI-01, FR-AUTH-03, FR-API-03 and F6–F7 remain open/partial as recorded.

**Secret/environment check:** the workspace has no `.git` metadata, so actual tracked-file status could not be queried; a temporary Git repository using this `.gitignore` showed `.env` ignored by `.gitignore:2` and `.env.example` not ignored. `.env.example` has blank values for `POSTGRES_PASSWORD` and `JWT_SECRET`; a redacted scan of docs/root config/backend/frontend source found no non-placeholder secret assignments. No secret value was copied into source comments, reports or docs. If local `.env` values were exposed or reused outside this machine, they should be rotated; values were not changed or committed.

**Verification results (exact commands):**
- `docker compose config --quiet` — pass (no output).
- `docker compose ps` — pass; `semantic-rag-postgres-1` (pgvector/pgvector:pg16) and `semantic-rag-redis-1` (redis:7-alpine) healthy; no API/migration/worker/beat/frontend Compose services.
- `uv lock --check` — pass; `uv run ruff check src tests migrations` — pass after removing an unused import from the test-only live-chat harness; `uv run ruff format --check src tests migrations` — pass after formatting the same harness string; `uv run mypy` — pass (50 source files); `uv run alembic check` — pass (no new upgrade operations).
- `uv run pytest -q` — **failed (2/116)**: `test_rag_chat_streams_grounded_answer_and_persists_messages` expects one `token` frame but the current stream emits multiple incremental tokens; `test_forwarded_host_is_ignored_by_default` receives 404 because public chat is disabled in that test fixture rather than the expected 403. These are known stale test expectations/setup from the uncommitted live-chat task and were not changed here.
- `corepack pnpm lint` — pass; `corepack pnpm typecheck` — pass; `corepack pnpm format:check` — pass; `corepack pnpm test` — pass (59/59); `corepack pnpm build` — pass (13 static pages generated).

**Change scope:** documentation/status corrections, a Compose comment, and non-behavioural lint/format cleanup in `backend/tests/fixtures/live_chat_harness.py` only. No runtime, API, database-schema or product-feature behavior was changed; no commit or push was made.

**Gate status:** D-052 remains the next approved live-chat end-to-end task and is not complete. No MVP acceptance or live-chat E2E completion is claimed.

## 2026-11-29 — D-052: live chat end-to-end verification
**Completed:** the approved live-chat-only gate is complete. The existing authenticated and public chat UI was pointed at the real FastAPI app with MSW disabled and verified through deterministic fixtures: a public indexed KB/document/chunk plus scripted embedding and LLM ports seeded into real PostgreSQL/pgvector and Redis. SSE tokens, sources, grounded citations, follow-up messages, persistence across reload, a real `SERVICE_UNAVAILABLE` SSE error with an incomplete assistant turn, and public-session isolation were all exercised in Chromium. The fixture answer is verification data only, not product data.

**Fixes made during D-052:** `settings_dependency` now reads `request.app.state.settings` so the origin guard honours the app under test/run rather than cached global settings (D-053); test settings explicitly fix `trust_proxy_headers=False`; the B7 SSE test accepts multiple incremental `token` frames; the live origin test enables public sessions before asserting forwarded-host rejection; the live harness flushes the seeded KB before dependent rows and uses the fixture filename as the document title; the live E2E spec uses an accepted email domain, a retention question to reach the scripted error path, and a message-count locator for the persisted conversation. No product feature was added beyond the settings-source correction.

**Verification results (exact commands):**
- `uv lock --check` — pass; `uv run ruff check src tests migrations` — pass; `uv run ruff format --check src tests migrations` — pass (167 files); `uv run mypy` — pass (50 source files); `uv run alembic check` — pass.
- `uv run pytest -q` — pass (116/116); `uv run pytest -q -m eval` — pass (3/3).
- `corepack pnpm lint` — pass; `corepack pnpm typecheck` — pass; `corepack pnpm format:check` — pass; `corepack pnpm test` — pass (59/59); `corepack pnpm build` — pass (13 static pages).
- Harness seed: `PUBLIC_CHAT_ENABLED=true TRUST_PROXY_HEADERS=true COOKIE_SECURE=false uv run python -m tests.fixtures.live_chat_harness` — pass.
- Harness server: `PUBLIC_CHAT_ENABLED=true TRUST_PROXY_HEADERS=true COOKIE_SECURE=false uv run uvicorn tests.fixtures.live_chat_harness:create_live_app --factory --host 127.0.0.1 --port 8000` — started; `/health` returned `{"status":"ok"}`.
- Live E2E: `LIVE_CHAT_E2E=1 NEXT_PUBLIC_API_MOCKING=false NEXT_PUBLIC_PUBLIC_CHAT_ENABLED=true corepack pnpm test:e2e --grep "live chat"` — pass (3/3: authenticated stream/citations/follow-up/reload persistence, real SSE error, public citation and session isolation).

**Known issue:** the persisted conversation title remains `New chat` because the UI creates the conversation before the first question, so backend `title_for` is only used when `conversation_id` is null. Persistence itself is proved via message count and assistant turns; title derivation remains a separate refinement. No real PDF original, cloud LLM or real-model quality calibration was used. F6/F7, D-036 refresh rotation, website sources, dedicated queues, PyMuPDF licensing, AC-12 logout/login re-authentication and MVP acceptance remain open.

**Gate status:** D-052 is complete at the gate; no further task is approved. No commit or push was made.

## 2026-11-29 — D-036: refresh rotation and reuse detection
**Completed:** the approved D-036 task is complete. `POST /api/v1/auth/refresh` is added to the backend and provisional contract. `AuthService.refresh` row-locks the presented token hash, rejects unknown/expired tokens, revokes the family for inactive users, rotates an active token within the same family in one transaction, and records `REFRESH_REUSE_DETECTED` plus family revocation when an already-revoked token is replayed. The route is rate-limited and covered by the router-level same-origin guard, and it sets the rotated httpOnly cookies through the existing cookie helper. The browser now retries one 401 through `apiFetch` and `streamSse`, deduplicates concurrent refreshes, and never reads the httpOnly cookies. Auth/login/register/logout and public routes are excluded from refresh retry. D-054 records the design; FR-AUTH-03 is now complete and the API has 30 registered paths.

**Files:** `backend/src/app/services/auth.py`, `backend/src/app/api/v1/auth.py`, `backend/tests/api/test_auth.py`, `backend/tests/api/test_b7_chat.py`, `docs/api/openapi.yaml`, `frontend/src/lib/api/generated.ts`, `frontend/src/lib/api/client.ts`, `frontend/src/lib/api/stream.ts`, `frontend/src/lib/api/client.test.ts`, `frontend/src/lib/api/stream.test.ts`, `frontend/src/mocks/handlers/auth.ts`, `frontend/e2e/auth.spec.ts`, `ARCHITECTURE.md`, `DECISIONS.md`, `TRACEABILITY.md`, `README.md`, `docs/FRONTEND_FIRST_PLAN.md`, `DEVELOPMENT_LOG.md`.

**Verification results (exact commands):**
- `uv lock --check` — pass.
- `uv run ruff check src tests migrations` and `uv run ruff format --check src tests migrations` — pass (167 files).
- `uv run mypy` — pass (50 source files).
- `uv run alembic check` — pass; no schema migration was needed.
- `uv run pytest --override-ini addopts= -q` — pass (125/125: includes rotation, replay/family revocation, missing cookie, rate limit and cross-origin refresh cases).
- `uv run pytest --override-ini addopts= -q -m eval` — pass (3/3).
- `corepack pnpm generate:api-types` — pass; refresh path generated into `src/lib/api/generated.ts`.
- `corepack pnpm lint`, `corepack pnpm typecheck`, `corepack pnpm format:check` — pass.
- `corepack pnpm test` — pass (63/63: 22 files, including JSON retry, failed-refresh, credential-exclusion and unauthorized-SSE retry cases).
- `corepack pnpm build` — pass (13 static pages).
- `NEXT_PUBLIC_API_MOCKING=true corepack pnpm test:e2e --grep "rotates an expired"` — pass (1/1 mock expiry recovery).
- `NEXT_PUBLIC_API_MOCKING=true corepack pnpm test:e2e` — pass (27 passed, 4 skipped with one Playwright worker; skips require `LIVE_CHAT_E2E` or `NEXT_PUBLIC_PUBLIC_CHAT_ENABLED`).

**Known issue:** the browser expiry-recovery E2E uses MSW fixtures, not the real backend; backend rotation/reuse is covered by API tests against the test database, and no live-browser refresh against the real FastAPI app was claimed in this gate. A two-worker Playwright run had one transient `admin document detail` timeout that passed on retry (26 passed, 1 flaky, 4 skipped); the single-worker rerun was clean. Refresh TTL resets on rotation, so this change does not add an absolute session lifetime. Website ingestion (D-034), dedicated queues, PyMuPDF licensing (D-018/OD-10), real-model calibration (OD-01/OD-02/OD-08), retention/performance decisions, F6/F7, AC-12 logout/login proof and MVP acceptance remain open.

**Gate status:** D-036 is complete at the gate; no subsequent task is approved. No commit or push was made.

## 2026-11-29 — UI discoverability (FR-UI-01)
**Completed:** the approved UI-discoverability task is complete. Anonymous visitors now get explicit **Sign in** and **Create account** actions in the global topbar, with the sign-in link preserving the current path as `next`. Signed-in admins get an **Admin console** shortcut to the existing `/admin` landing page; the shortcut is UX-only and the backend remains the authorization boundary. No PRD, contract, backend, F6, F7 or architecture change was made.

**Files:** `frontend/src/features/auth/session-status.tsx`, `frontend/src/features/auth/session-status.test.tsx`, `frontend/src/mocks/handlers/auth.ts`, `frontend/e2e/auth.spec.ts`, `frontend/e2e/admin.spec.ts`, `TRACEABILITY.md`, `DEVELOPMENT_LOG.md`.

**Verification results (exact commands):**
- `corepack pnpm lint` — pass.
- `corepack pnpm typecheck` — pass.
- `corepack pnpm format:check` — pass.
- `corepack pnpm test` — pass (66/66: 23 files).
- `NEXT_PUBLIC_API_MOCKING=true corepack pnpm test:e2e --grep "anonymous home|admin console"` — pass (2/2).
- `NEXT_PUBLIC_API_MOCKING=true corepack pnpm test:e2e` — pass (29 passed, 4 skipped with one Playwright worker; skips require `LIVE_CHAT_E2E` or `NEXT_PUBLIC_PUBLIC_CHAT_ENABLED`).
- `corepack pnpm build` — pass (13 static pages).

**Fixes made during verification:** the mock `/auth/me` and `/auth/refresh` handlers now honour a `mock_signed_out=1` fixture cookie with a contract-shaped 401, so the anonymous E2E does not get silently re-authenticated by the mock refresh handler. The dynamic admin document-detail E2E waits up to 15 seconds for its first heading because the route is compiled on first navigation on this filesystem; the assertion itself is unchanged. A previous full run failed once on that compile delay before the timeout adjustment; the rerun was clean.

**Known issue:** the topbar admin shortcut uses the `role` value returned by `/auth/me` as UX only; it does not grant access. FR-UI-01 remains ◐ because user management and API info pages remain F6. No real-backend browser verification was added in this UI-only task. Website ingestion, dedicated queues, PyMuPDF licensing, real-model calibration, F6/F7, AC-12 logout/login proof and MVP acceptance remain open.

**Gate status:** this UI-discoverability task is complete; no new task is approved by it. No commit or push was made.

## 2026-11-29 — Documents-only expansion spec
**Completed:** the approved documents-only task records the requested product expansions as future work without changing runtime behaviour. It adds proposed requirement IDs `FR-ADM-04…08`, `FR-SRC-01…03`, `FR-MDL-01`, `FR-CFG-01…02`, `FR-AGT-01…02`, `FR-EMB-01` and `FR-CHT-06`; acceptance criteria `AC-17…AC-26`; open decisions `OD-11…OD-20`; expansion packages `E1…E9`; and decisions `D-055…D-064`. Existing delivered items (common login/sign-up, admin landing page, no-sign-in public chat, topbar auth/admin discoverability, config-driven chunking/embedding and existing admin document flows) are explicitly not re-scoped. F6/F7 remain separate baseline work.

**Files:** `PRD.md`, `DECISIONS.md`, `ARCHITECTURE.md`, `TRACEABILITY.md`, `DEVELOPMENT_LOG.md`. No backend, frontend, contract, generated-type, migration, config fixture or test file was changed.

**Verification results:** documents-only consistency review passed: PRD §20 IDs match TRACEABILITY proposed rows, `AC-17…AC-26` match both documents, `E1…E9` gates align with `OD-11…OD-20`, and `D-055…D-064` align with ARCHITECTURE §25. No executable test, lint, build or migration command was run because no code or contract changed.

**Known issue:** all expansion requirements remain **☐ planned / not implemented**. No document delete, user create/delete/grant/revoke, global processing monitor, KB explorer, chat/query metrics, website or DB source, LLM registry, MCP/agent scheme, embeddable widget or admin cross-user transcript view exists in code. Several items are blocked by privacy, source-policy, metrics-definition or runtime-config decisions. The Git baseline from A1 is still unresolved, so no audit/F6 gate is restarted here. No MVP, production-readiness or deployed-product claim is made.

**Gate status:** this documents-only spec is complete; each E-package needs its own approval and implementation gate. No commit or push was made.

## 2026-11-29 — E1 document archive/restore
**Completed:** OD-11/D-065 is implemented as the separate E1 gate. Admin-only archive sets `archived_at`/`archived_by` and appends `DOCUMENT_ARCHIVED`; admin-only restore clears them, appends `DOCUMENT_RESTORED`, and returns 409 when the document is not archived. Originals, versions, `status` and `active_version_id` are unchanged. Archived documents are excluded from retrieval, default admin lists, dedupe/processing actions and admin stats in SQL; admin detail and `include_archived` list access remain explicit. The frontend exposes archive/restore actions in the table and detail view plus an archived-view filter, with mock handlers and fixtures updated.

**Files:** `backend/src/app/db/models/catalog.py`, `backend/migrations/versions/d0651f2a3b4c_add_document_archive_fields.py`, `backend/src/app/schemas/documents.py`, `backend/src/app/services/document_actions.py`, `backend/src/app/services/documents.py`, `backend/src/app/services/admin.py`, `backend/src/app/services/vector_store.py`, `backend/src/app/api/v1/documents.py`, `backend/tests/api/test_documents.py`, `backend/tests/api/test_b7_chat.py`, `backend/tests/integration/test_b6_retrieval.py`, `docs/api/openapi.yaml`, `frontend/src/lib/api/generated.ts`, `frontend/src/lib/api/mutations.ts`, `frontend/src/lib/api/mutations.test.ts`, `frontend/src/features/documents/*`, `frontend/src/mocks/fixtures.ts`, `frontend/src/mocks/handlers/catalog.ts`, `frontend/e2e/admin.spec.ts`, and PRD/ARCHITECTURE/TRACEABILITY status updates.

**Verification results:** backend ruff check + format, mypy and the full 128-test pytest suite passed; eval passed 3/3; Alembic `upgrade head`, `downgrade -1`/`upgrade head` and `check` were clean. Frontend OpenAPI types were regenerated; lint, typecheck, format check, Vitest 67/67, mock Playwright 30 passed/4 skipped and `next build` all passed. The first full Playwright run was interrupted when a pre-existing background dev server reached its two-hour timeout mid-suite; a clean rerun with Playwright owning the server passed.

**Known issue:** E1 is archive/restore only; full document CRUD, user privilege changes, cross-user transcripts, operations metrics, website/DB sources, runtime model/config controls, agents and the embeddable widget remain unimplemented. The workspace still has no `.git` directory, so no commit or push was made and the A1 Git baseline remains unresolved. No MVP, production-readiness or deployed-product claim is made.

**Gate status:** E1 is complete at its own gate. E2–E9 remain blocked by their separate decisions and are not authorized by this change.

## 2026-11-29 — Git configuration
**Completed:** initialized a local Git repository on branch `main`, set `origin` to `https://github.com/aliusmanamjad/lda-AI`, created baseline commit `491f316`, merged the remote initial README non-destructively as `1500ddc`, and pushed `main` to `origin`. `AUDIT_REPORT.md` records the updated A1 evidence while preserving the original halted-state finding.

**Verification results:** `git remote -v` shows matching fetch/push URLs; `git check-ignore -v` confirms `.env`, `frontend/node_modules` and `backend/.venv` are ignored; `git diff --cached --check` and `git diff --exit-code` pass; `git ls-remote --heads origin` showed remote commit `4982d30` before the push, so a force-push was avoided. The remote README note was preserved in the project README, and `git push -u origin main` reported `4982d30..1500ddc`.

**Known issue:** none for the Git baseline gate. Product expansion work E2–E9 remains blocked by its own decisions; no MVP, production-readiness or deployed-product claim is made.

**Gate status:** Git baseline is committed and pushed. Stage A may resume; no additional task is approved by this Git configuration change.

## 2026-12-06 — S0 baseline reset + F6 admin management & API info
**Completed:** restored a clean, reproducible baseline on branch `s0/baseline` from `main @ e905a51` without losing prior work (snapshot branches `backup/s0-snapshot-2026-12-04` / `wip/x8-llm-seed` at `46862d2` preserve the pre-reset tree). Added `.gitattributes` (`* text=auto`, LF for source/config, binary rules), normalized 45 tracked text files to LF and set `core.autocrlf=false`. Reconciled the dev DB to baseline head (dropped unreferenced LLM tables, reset `alembic_version` to `d0651f2a3b4c`). Implemented F6: backend audit `action`/`target` SQL filters + test; OpenAPI audit params and nullable `AuditLog.actor_user_id`; regenerated `generated.ts`. Added frontend feature modules `users/`, `audit/`, `api-keys/`, shared `pagination.tsx`, routes `(admin)/admin/{users,audit,api-keys}` and `(app)/api-info`, mutations `updateUser`/`createApiClient`/`revokeApiClient`, Zod page schemas, nav links, `/openapi.json` rewrite, and Vitest coverage. Updated `docs/FRONTEND_FIRST_PLAN.md` (F6 done, F7 deferred), `TRACEABILITY.md`, `AUDIT_REPORT.md` (2026-12-06 Stage A rerun), and wrote the agent-readable `COMPLETION_PLAN.md`.

**Files:** `.gitattributes`, `backend/src/app/api/v1/admin.py`, `backend/src/app/services/admin.py`, `backend/tests/api/test_admin.py`, `docs/api/openapi.yaml`, `frontend/src/lib/api/{types,schemas,queries,mutations,generated}.ts`, `frontend/src/lib/api/schemas.test.ts`, `frontend/src/features/{users,audit,api-keys}/*`, `frontend/src/components/layout/pagination.tsx`, `frontend/src/app/(admin)/admin/{users,audit,api-keys}/page.tsx`, `frontend/src/app/(app)/api-info/page.tsx`, `frontend/src/features/admin/admin-nav.tsx`, `frontend/src/components/layout/workspace-nav.tsx`, `frontend/next.config.ts`, `docs/FRONTEND_FIRST_PLAN.md`, `TRACEABILITY.md`, `AUDIT_REPORT.md`, `COMPLETION_PLAN.md`.

**Verification results:**
- Backend: `ruff format --check` / `ruff check` pass; `uv run mypy` → 50 files, no issues; `pytest -m "not integration and not eval"` 95 passed; `-m integration` 30 passed; `-m eval` 3 passed.
- Migrations: `alembic current` = `d0651f2a3b4c (head)`; `alembic check` clean; scratch DB `upgrade head → downgrade base → upgrade head` clean (scratch dropped).
- Frontend: `pnpm generate:api-types` regenerated; `eslint` exit 0; `tsc --noEmit` clean; `prettier --check` all matched; Vitest 75/75; `next build` 17 routes including `/admin/users`, `/admin/audit`, `/admin/api-keys`, `/api-info`.
- Contract: `paths` = 31 and `test_b7_contract_paths_are_registered` asserts 31 — in sync.

**Known issues:** F7 hardening (axe/WCAG pass, full Playwright suite, query-key invalidation audit) remains deferred; the F6 role-change/key-create Playwright flows were **not** added or run, and Playwright e2e was not run on this tree. F6 is complete for implementation + unit/API evidence only. Baseline RAG was preserved, not rebuilt. No production-readiness or MVP claim is made.

**Gate status:** S0, Stage A rerun, Stage C (`COMPLETION_PLAN.md`) and F6 are complete at their gates. All changes were committed on `s0/baseline` (`ac4bd17`) and pushed to `origin/s0/baseline` as the S0+F6 baseline. X1 and the X2–X10 packages remain unstarted and require explicit approval.

## 2026-12-06 — S1 / F7 frontend hardening
**Completed:** delivered F7 hardening under D-066. Added a transient-only retry policy (`src/lib/api/retry.ts`: network/408/425/429/5xx retried once, permanent 4xx never) wired into `query-client.ts` and `use-session.ts`. Converted ad-hoc query-key literals into invalidation roots (`documentsRoot`, `duplicatesRoot`, `usersRoot`, `auditLogsRoot`, `conversationsRoot`) so a single `invalidateQueries` refreshes every filter variant and detail view; mutations now also refresh `adminStats` and `auditLogsRoot` where those totals/events change. Switched every error boundary to the Next 16.3+ `retry` prop and added `global-error.tsx` (self-contained, replacing the root layout) plus a public `(public)/error.tsx`. Made the dev-only mocks stateful: multiple users, real role/`is_active` updates, API-key create/revoke with `revoked_at`, and audit recording, so browser flows prove invalidation rather than static fixtures. Added Playwright `e2e/admin.spec.ts` F6 coverage (role change with self-edit disabled, API-key create + revoke) and axe checks on `/admin/users`, `/admin/audit`, `/admin/api-keys` and `/api-info`.

**Files:** `frontend/src/lib/api/retry.ts`, `retry.test.ts`, `query-client.ts`, `query-keys.ts`, `query-keys.test.ts`; `frontend/src/hooks/use-session.ts`; `frontend/src/features/{users,api-keys,documents,duplicates,knowledge-bases,chat}/use-*.ts`; `frontend/src/app/{error,global-error}.tsx`, `frontend/src/app/(admin)/error.tsx`, `frontend/src/app/(app)/error.tsx`, `frontend/src/app/(public)/error.tsx`; `frontend/src/mocks/fixtures.ts`, `frontend/src/mocks/handlers/catalog.ts`; `frontend/e2e/admin.spec.ts`; `docs/FRONTEND_FIRST_PLAN.md`, `TRACEABILITY.md`, `DECISIONS.md` (D-066), `COMPLETION_PLAN.md`.

**Verification results:**
- Frontend: `eslint` exit 0; `tsc --noEmit` clean; `prettier --check` all matched; Vitest 79/79 (29 files, incl. `retry.test.ts` and expanded `query-keys.test.ts`); `next build` 17 routes.
- Playwright (mock mode, `NEXT_PUBLIC_API_MOCKING=true`): full suite **36 passed / 4 skipped** — the 3 `live-chat` specs behind `LIVE_CHAT_E2E=1` and 1 public-flag-off spec; `admin.spec.ts` 14/14 including the two new F6 flows and management-page axe. A stale dev server on port 3000 was killed so Playwright owned the server.
- Backend: unchanged in this slice; last run this session was green (ruff format/check, `uv run mypy` 50 files, pytest API 95 / integration 30 / eval 3, Alembic head `d0651f2a3b4c` + `alembic check` clean).

**Known issues:** live-backend Playwright was not rerun in this slice (still opt-in via `LIVE_CHAT_E2E=1` with MSW off); automated axe is evidence, not a full manual WCAG 2.1 AA audit. Baseline RAG was preserved, not rebuilt. No production-readiness or MVP claim.

**Gate status:** S1/F7 hardening is complete at its gate. Changes are committed locally on `s0/baseline` and no push was performed. X1 and the X2–X10 packages remain unstarted and require explicit approval.

## 2026-12-07 — Trusted-proxy and same-origin hardening (D-067)
**Completed:** `X-Forwarded-Host`, `X-Forwarded-Proto` and `X-Forwarded-For` are honoured only when `TRUST_PROXY_HEADERS=true` and the direct peer is listed in the new `TRUSTED_PROXY_IPS` allow-list (comma-separated IPs/CIDRs, validated when settings load). The same-origin guard resolves the browser-facing scheme and host only from a trusted peer and compares both against `Origin`; unsafe requests carrying an `access`, `refresh` or `pubsid` cookie are rejected when `Origin` is absent, while API-key clients may omit it. Rate-limit identity uses the direct peer unless the proxy is allow-listed. `create_app` logs a warning when trust is enabled with an empty allow-list. `.env.example`, README, ARCHITECTURE §13 and D-067 document the setting.

**Files:** `backend/src/app/core/proxy.py` (new), `backend/src/app/api/deps.py`, `backend/src/app/api/v1/auth.py`, `backend/src/app/core/{config,rate_limit}.py`, `backend/src/app/main.py`, `backend/tests/unit/{test_proxy.py (new),test_config.py}`, `backend/tests/api/{test_live_chat_origin.py,test_auth.py}`, `backend/tests/conftest.py`, `.env.example`, `README.md`, `ARCHITECTURE.md`, `DECISIONS.md`, `TRACEABILITY.md`, `COMPLETION_PLAN.md`, `docs/X1_SLICE_PLAN.md` (new).

**Tests performed (results):**
- `uv lock --check`, `uv run ruff check src tests migrations`, `uv run ruff format --check src tests migrations` (170 files), `uv run mypy` (50 files) and `uv run alembic check` — pass; no migration.
- `uv run pytest` — pass (149/149: 116 non-integration, 30 integration, 3 eval). New coverage: 14 proxy/limiter/origin unit cases, 3 settings allow-list cases, 6 trusted-proxy API cases, cookie-without-Origin rejection.
- Frontend unchanged in this task: `corepack pnpm lint`, `typecheck`, `format:check`, `test` (79/79) and `build` (17 routes) — pass.
- Mock Playwright (`NEXT_PUBLIC_API_MOCKING=true`) — 36 passed / 4 skipped (3 live-chat behind `LIVE_CHAT_E2E=1`, 1 public-flag-off).
- Live E2E against the real app: seeded the deterministic harness, ran uvicorn on `127.0.0.1:8000` with `TRUST_PROXY_HEADERS=true TRUSTED_PROXY_IPS=127.0.0.1,::1`, then `LIVE_CHAT_E2E=1 NEXT_PUBLIC_API_MOCKING=false NEXT_PUBLIC_PUBLIC_CHAT_ENABLED=true corepack pnpm test:e2e --grep "live chat"` — pass (3/3: authenticated stream/citations/follow-up/reload persistence, real SSE error, public citation and session isolation). This proves the Next.js rewrite still forwards `Origin` and that the local proxy peer is admitted. Fixture KB/document/chunk/embeddings, live test users, conversations and public sessions were deleted afterwards; all tested tables are back to 0 rows.

**Fixes made during this task:** the shared `TestClient` now sends `Origin: http://testserver` because the guard rejects cookie-authenticated unsafe requests without it (browser-like behaviour); the two auth rate-limit tests use distinct direct peer addresses instead of a spoofable `X-Forwarded-For` header, which also exercises the limiter identity path; trusted-proxy tests build apps with a controllable ASGI peer address. The startup warning names the empty allow-list so a misconfigured deployment is visible instead of silently ignoring forwarded headers.

**Known issue:** `TRUST_PROXY_HEADERS=true` with an empty `TRUSTED_PROXY_IPS` now ignores forwarded headers by design (startup warning). Live-chat Playwright remains opt-in. X1 has not started; its proposed scope is `docs/X1_SLICE_PLAN.md`.

**Gate status:** D-067 is complete at its gate. S1/F7 and D-067 are committed locally on `s0/baseline`; no push was performed. X1 and the X2–X10 packages require explicit approval.

## 2026-12-07/08 - D-068: optional reasoning_effort for the local LLM
**Completed:** added `LLM_REASONING_EFFORT` (`none`/`low`/`medium`/`high`, optional; blank = unset) and a before-validator that lowercases and normalizes it. The OpenAI-compatible adapter adds `reasoning_effort` to the streaming payload only when configured, so cloud payloads are unchanged when the setting is absent. The local `.env` uses `none`; `.env.example` documents why (Ollama's `/v1` endpoint ignored `think:false`, so Qwen3:8b spent the token budget on hidden reasoning and returned no content). No prompt, chunking, embedding model or retrieval threshold changed.

**Files:** `backend/src/app/core/config.py`, `backend/src/app/services/llm_provider.py`, `backend/tests/unit/test_b7_llm_provider.py`, `.env.example`, `DECISIONS.md` (D-068).

**Verification:** the provider unit test covers configured and unset payloads; `ruff check`/`ruff format --check`, `uv run mypy` (50 files) and the full unit+eval run (75 passed on 2026-12-08) are green. Live Ollama with `none`: the first grounded X1 answer arrived in 74.44 s; earlier attempts with thinking enabled produced sources but no tokens within the 180 s timeout.

**Known issue:** this is an adapter capability fix, not an answer-quality fix. Local CPU generation remains slow (the four X1 questions took 74-279 s each).

**Gate status:** owner-approved fix; uncommitted pending the X1 close-out approval.

## 2026-12-08 - X1 real-document vertical slice (gate FAILED at X1-AC4)
**Slice:** X1, branch `s0/baseline`, HEAD `a032fc6` plus the uncommitted D-068 adapter change. Execution followed `docs/X1_SLICE_PLAN.md`; no prompt, chunking, embedding-model or retrieval-threshold tuning was performed.

**Real source:** `lda-building-regulations-2019.pdf`, 113 digital pages, 2,094,700 bytes, SHA-256 `9901c6a9d5decf8b8e85d0570ab80787dd1e3dc3d15bd3f819e7389371797ffa`; KB `27d67935-c820-4e64-a340-3f0ec929a35b` ("LDA Building Regulations"); document `062ea58a-0c6a-4b6b-a7b7-c1517b68d8fd`; version `c732aa1c-2efe-493e-a332-eb9f633317f5`. The authoritative original was `data/documents/99/<sha>.pdf`; 228 artifacts were written under `data/extracted/c732aa1c-.../`; no `*.part` remained.

**Commands / environment:** API `uv run uvicorn app.main:app --host 127.0.0.1 --port 8000` with `TRUST_PROXY_HEADERS=true`, `TRUSTED_PROXY_IPS=127.0.0.1,::1`, `LLM_REASONING_EFFORT=none`; worker `uv run celery -A app.workers.tasks:celery_app worker -Q processing --concurrency=1`; ingestion via `POST /api/v1/documents/inbox-scan`; evidence via a one-off SSE harness (outside the repo). Config: e5-small 384-dim CPU, chunk 1000/150, top-k 5, min score 0.30, prompt v1, qwen3:8b.

**Lifecycle (processing_jobs):** VALIDATE 0.112 s, EXTRACT 7.403 s, NORMALIZE 3.276 s, DEDUPE 3.101 s, CHUNK 1.407 s, EMBED 251.660 s, INDEX 0.024 s; all SUCCEEDED on attempt 1; OCR PENDING (not required for a digital PDF). 394 chunks = 394 embeddings; `documents.active_version_id` pointed at the version.

**Live questions (SSE, 5 sources each, evidence_level GROUNDED):**
- Q1 "What is the maximum ground coverage for a public building plot of up to 1 Kanal?" - 200 in 74.44 s; answer "65% [17ec9e77-...]" citing page 24; supported by the page-24 table.
- Q2 follow-up "What maximum height and FAR apply to that same plot size?" - 200 in 279.26 s; answer "150 m / FAR 1:16 [725251a0-...]" citing page 86; the cited chunk is a "2-KANAL UPTO 25-KANAL" trade-centre table, so the rules are wrong for a 1-Kanal public-building plot.
- Q3 "For a public building on a 1 Kanal plot, what are the maximum ground coverage, building height, and FAR?" - 200 in 233.48 s; answer "65% / 90 ft / FAR 1:2 [b3bac477-...]" citing page 30; the cited chunk is an industrial-zone table.
- Q4 no-evidence "What is the capital of France?" - 200 in 92.57 s; 5 chunks (0.746961-0.743039), 5 citations, evidence_level GROUNDED, answer text "I do not know." plus five citations. The API log shows 5 Ollama calls for the 4 questions (Q1 answer, Q2 rewrite, Q2 answer, Q3 answer, Q4 answer), so the no-evidence short-circuit was not used.

**Persistence / isolation:** the Q1/Q2 conversation persisted 4 messages; a second authenticated user received 404 for the foreign conversation and an empty list after login (the first scripted check returned 401 because it had not established a session; the follow-up login/404/list check is the recorded result).

**Real-corpus retrieval eval (one-off, real e5/DB):** hit@5 0.80, MRR 0.70 over 5 answerable cases; the 1-Kanal-to-30-Marla case missed; "capital of France" returned 5 chunks at 0.743-0.747. The repo eval sets remain synthetic (hand-authored scores/fake LLM); no real-corpus answer harness exists.

**Checks:** `uv lock --check`, ruff check/format, mypy 50 files, `alembic check` clean at `d0651f2a3b4c` (no migration); `pytest tests/unit tests/eval` 75 passed without the DB override; `POSTGRES_DB=rag_test pytest tests/api tests/integration` 75 passed against a disposable `rag_test` database. Frontend `eslint`, `tsc`, `prettier --check`, Vitest 79/79 passed.

**AC result: FAILED at X1-AC4.** AC1/AC2/AC7 passed at execution; AC3/AC5/AC6 were partial; AC4 failed (real LLM call, GROUNDED with 5 citations). No threshold/prompt/chunking/embedding change was made. Q2/Q3 evidence selection is a separate quality defect requiring owner direction and an eval-gated fix.

**Known issues:** no browser UI run for the real document (API/SSE evidence only); local CPU latency 74-279 s per question; no real-corpus answer eval; the API's 503s during the run were memory pressure from three concurrent API processes each holding e5 plus Ollama's 5.9 GB model (free RAM 0.74 GB), not an LLM timeout; after killing the extra processes, one clean instance answered all four questions. Frozen `created_at` defaults affect five tables (D-069). The destructive test fixture is D-070.

**Gate status:** X1 is FAILED at AC4 and is not approved. X3 and the X2-X10 packages are not authorized. No MVP, production-readiness or deployment claim is made.

## 2026-12-08 - INCIDENT: X1 evidence database destroyed by a stray test run
**What happened:** at 14:47 local (09:47 UTC) a `uv run pytest` process (PID 5396 -> pytest 2064 -> python 20160) started without `POSTGRES_DB=rag_test` and without a CLI filter. The first test that used the `api` fixture called `conftest._truncate`, which executed `TRUNCATE TABLE ... RESTART IDENTITY CASCADE` against the default `rag` database and committed. The process was stopped at ~14:50, but the truncate had already committed.

**Data lost:** documents=1, document_versions=1, chunks=394, chunk_embeddings=394, users=2, conversations=13, messages=24, audit_logs=37 (the X1 rows plus the local admin/observer users, transcripts and audit history). The original PDF (`data/documents/99/<sha>.pdf`, SHA-256 verified), the 228 extracted artifacts and the external evidence files (`x1_live_evidence.json`, `x1_real_eval.json`, API logs) survive. No SQL dump, base backup, WAL archive or replication slot exists; the truncated relations were replaced, so the DB rows are not recoverable through PostgreSQL.

**Root cause:** the test suite is destructive by design and keys off the configured database; there is no fail-closed guard on the database name, and a stray/duplicated full-suite run used the default `.env` (`rag`). D-070 was already recorded as a proposed fix; this incident proves it is urgent. It is not a code regression in the product path.

**Impact on X1:** the historical execution results and AC table in `docs/X1_SLICE_PLAN.md` section 10 remain the record of what was observed, but the live DB no longer backs them. Re-ingestion would create new UUIDs (document/version/chunk IDs are uuid4), so the old citation IDs cannot be reproduced; a fresh X1 run after remediation is required for a live DB gate. AC7 reconciliation is therefore historical, not current. The inventory row is marked DB_LOST.

**Follow-up (owner decision required):** implement D-070 before any further test or ingestion run; decide whether to re-ingest the PDF and re-run X1 after the AC4 remediation; keep the original/artifacts or archive them. No commit was made.

## 2026-12-08 - D-070 guard and real-corpus retrieval calibration (D-071)
**Completed:** (1) the test harness now fails closed: `backend/tests/db_safety.py` accepts only database names that are explicitly test-only (`*_test` or `test_*`), and the `api` fixture and `_truncate` refuse to connect or truncate otherwise. (2) A new opt-in real-corpus eval (`backend/tests/eval/test_real_retrieval_eval.py`, `REAL_RETRIEVAL_EVAL=1`) replays extract -> normalize -> chunk -> embed in memory against the real 113-page PDF and the real e5 model, then measures answerable hit/MRR, no-evidence top scores and a threshold sweep. It opens no database connection. (3) `RETRIEVAL_MIN_SCORE` was calibrated from 0.30 to **0.83** and applied to `config.py`, `.env.example` and the local `.env` (D-071).

**Files:** `backend/tests/db_safety.py` (new), `backend/tests/unit/test_db_safety.py` (new), `backend/tests/eval/test_real_retrieval_eval.py` (new), `backend/tests/eval/real_retrieval_cases.json` (new), `backend/tests/conftest.py`, `backend/tests/unit/test_config.py`, `backend/src/app/core/config.py`, `.env.example`, `.gitignore`, `DECISIONS.md` (D-070 status, D-071), `README.md`, `TRACEABILITY.md`, `COMPLETION_PLAN.md`, `docs/X1_SLICE_PLAN.md`.

**Tests performed (results):**
- `pytest tests/api -x` without `POSTGRES_DB`: aborts with `UnsafeTestDatabaseError` before any truncation - the fail-closed path works.
- `POSTGRES_DB=rag_test uv run --group dev pytest -q`: 163 passed, 1 skipped (the opt-in real eval) after making `test_database_url_encodes_credentials` independent of the ambient `POSTGRES_DB`.
- Real-corpus eval (e5-small CPU, chunk 1000/150, top-k 5, 394 chunks): 12 answerable, 8 no-evidence, 2 diagnostics. hit@5 0.833, MRR 0.736. No-evidence max 0.8063 ("boiling point of water"); answerable min relevant 0.8487 (fire resistance). Separation band (0.8063, 0.8487]; feasible thresholds 0.81-0.845; recommended and configured 0.83.
- At 0.83 all 8 no-evidence cases return zero chunks and all 12 answerable cases keep at least one relevant chunk. The eval passes; the old 0.30 failed it.
- Report: `backend/.eval/reports/real-retrieval-2026-12-08T112451-842384-0000.json` (local, gitignored).

**Known issues:** the near-domain diagnostic "maximum building height in New York City" scores 0.8356, above 0.83, so the threshold alone does not reject every unanswerable-but-related question; the LLM uncertainty path still covers those. Two answerable cases miss, including the owner-suggested "Documents required for commercial building above 48 feet?" (returns pages 19-21, not 90-91) - a retrieval quality defect, not a threshold defect. The band is narrow and comes from one document; it must be re-measured if the embedding model, chunking or corpus changes.

**Gate status:** the X1-AC4 remediation is prepared but X1 has **not** been re-run; the gate remains FAILED until a fresh X1 run passes all criteria. No commit was made.

## 2026-12-08/09 - X1 rerun after D-070/D-071: all seven ACs pass
**Slice:** X1 rerun on the real stack (FastAPI + Celery worker + Ollama, e5-small CPU, qwen3:8b, `RETRIEVAL_MIN_SCORE=0.83`). No prompt, chunking or embedding-model change.

**Real source:** the same `lda-building-regulations-2019.pdf` (SHA-256 verified), re-ingested from the immutable original via `POST /api/v1/documents/inbox-scan`. New IDs: document `c72a85e3-1a75-491e-9402-71546ad7fcc2`, KB `Inbox` (`833cf380-7686-4f5a-85d7-fed10e4a1824`), version `8ffc4393-7750-40f2-891c-fd6e7a7faa05` (v1, `INDEXED`, 113 pages, active). 394 chunks = 394 embeddings.

**Lifecycle (processing_jobs):** VALIDATE 0.065 s, EXTRACT 5.152 s, NORMALIZE 2.125 s, DEDUPE 4.171 s, CHUNK 1.808 s, EMBED 123.428 s, INDEX 0.016 s; all SUCCEEDED on attempt 1; OCR PENDING (not required).

**Environment note:** the first chat calls returned 503 (`ServiceUnavailableError: The language model is unavailable`) from the long-running API process, even though Ollama answered directly on 127.0.0.1. Restarting the API with `LLM_BASE_URL=http://127.0.0.1:11434/v1` fixed it; every subsequent call succeeded. `localhost` still resolves to `::1` first while Ollama listens on IPv4 only, so the README's IPv4 remedy remains relevant.

**Live questions (SSE):**
- Q1 "What is the maximum ground coverage for a public building plot of up to 1 Kanal?" - 200 in 315.51 s; `GROUNDED`, 5 sources; answer "65 % [fb945295-...]" citing page 24 (supported).
- Q2 follow-up "What maximum height and FAR apply to that same plot size?" - three earlier attempts returned 503; the successful retry took 361.82 s, `GROUNDED`, 5 sources (pages 25, 88, 86, 13, 25); answer "45 feet / FAR 1:2.2 [5a5e791c-...]" citing a page-25 chunk - again not the authoritative table for the asked plot.
- Q3 "For a public building on a 1 Kanal plot, what are the maximum ground coverage, building height, and FAR?" - 200 in 253.11 s; `GROUNDED`, 5 sources (pages 11, 30, 88, 88, 25); answer "65 % / 90 ft / FAR 1:2" from mixed chunks.
- Q4 no-evidence "What is the capital of France?" - 200 in **0.88 s**; `NO_EVIDENCE`, 0 sources, `evidence_count=0`, configured uncertainty text. Ollama's server log shows no chat request inside the Q4 window, so **no LLM call was made**.
- Q5 owner-suggested "Documents required for commercial building above 48 feet?" - 200 in 353.35 s; `GROUNDED`, 5 sources (pages 19, 21, 34, 19, 20) and a hedged answer; the page 90-91 required-documents chunks were not retrieved.

**Browser check (Playwright, real UI at 127.0.0.1:3000):** the admin conversation renders 2 assistant messages, 5 user messages and 10 source chips; after reload the counts and the first answer are identical. Observer login 200; the conversation is not listed for the observer and `GET /conversations/{id}` returns 404.

**AC result: all seven pass** (AC3 on citation mechanics, with the quality caveat). AC4 is met without weakening it: no chunks, no LLM call, uncertainty response.

**Known issues:** retrieval misses 2/12 answerable cases (1 Kanal-30 Marla; the owner-suggested query); the near-domain "New York City height" query still exceeds 0.83; three failed 503 attempts persisted user-only messages in the Q1 conversation (5 user vs 2 assistant); one Ollama generation returned 500 before a successful retry.

**Gate status:** submitted for owner approval. No commit was made.

## 2026-12-09 - Premium auth UI slice (login) with responsive and a11y baseline
**Completed:** redesigned the auth shell and the sign-in page. The shell is a responsive split layout: a brand panel (primary surface, token-based decorative gradients, feature highlights) from `lg` upward, and a single-column form area on mobile with a compact header, theme toggle, skip link and footer. The login page is now a flat premium block (eyebrow, h1, description, form) instead of a card. The `Sign in` heading and button names used by the Playwright auth spec were kept. Low-contrast text on the brand panel and the color-only register link found by axe were fixed in the same slice.

**Files:** `frontend/src/app/(auth)/layout.tsx`, `frontend/src/app/(auth)/login/page.tsx`, `frontend/src/features/auth/login-form.tsx`, `docs/PREMIUM_UI_ROADMAP.md` (new), `.gitignore` (unchanged in this slice).

**Tests performed (results):**
- `corepack pnpm lint`, `typecheck` (`tsc --noEmit`), `format:check` and `vitest run` (29 files / 79 tests) - pass.
- `corepack pnpm build` - pass (17 routes).
- Live render checks against `pnpm start` at 1440x900 and 390x844: 0 px horizontal overflow on `/login` and `/register`, heading/email/password/button visible, axe **0 violations at both widths**, no console errors. Light/dark and mobile screenshots were written to `C:\Users\ali.usmanamjad\AppData\Local\Temp\opencode\premium-login-{light,dark,desktop,mobile}.png` (local evidence, not committed).

**Known issues:** `/register` still uses the older card composition inside the new shell; no Playwright spec covers the new auth layout yet; the visual check is screenshot-based, not a manual WCAG audit.

**Gate status:** UI slice delivered for review. No commit was made; the remaining sections are sequenced in `docs/PREMIUM_UI_ROADMAP.md`.

## 2026-12-10 - U2: Admin shell and dashboard (responsive)
**Completed:** grouped the admin navigation into Workspace / Library / Administration with icons, and added a shared `MobileNav` disclosure (re-mounts per path so it closes after navigation) to the admin and workspace layouts - previously the sidebar was completely hidden below `md` with no replacement. Rebuilt the admin overview: stat cards with icons and deep links, a pipeline-coverage card (indexed documents and embedded chunks meters derived from the API totals), a needs-attention card (failed jobs, duplicates, OCR) and retained recent activity. Added quick actions to the page header. Fixed the shared `Table` scroll container to be keyboard-focusable (axe `scrollable-region-focusable`), which benefits every table page on mobile.

**Files:** `frontend/src/components/layout/{sidebar,mobile-nav,workspace-nav}.tsx`, `frontend/src/components/ui/table.tsx`, `frontend/src/features/admin/{navigation.tsx (new),admin-nav,admin-dashboard}.tsx`, `frontend/src/app/(admin)/layout.tsx`, `frontend/src/app/(app)/layout.tsx`, `frontend/src/app/page.tsx`, `frontend/src/app/(admin)/admin/page.tsx`, `docs/PREMIUM_UI_ROADMAP.md`.

**Tests performed (results):**
- `corepack pnpm lint`, `typecheck`, `format:check` and `vitest run` (29 files / 79 tests) - pass.
- Production build - pass.
- Authenticated live check against `pnpm start` at 1440x900 and 390x844: `/admin` renders the heading, "Duplicate candidates" stat and "Recent activity"; **axe 0 violations at both widths**; 0 px horizontal overflow; 10 nav links in the desktop sidebar and in the opened mobile menu (`Dashboard`, `Chat`, `API info`, `Overview`, `Knowledge bases`, `Documents`, `Duplicates`, `Users`, `Audit log`, `API keys`); active link marked with `aria-current="page"`. Screenshots: `C:\Users\ali.usmanamjad\AppData\Local\Temp\opencode\u2-admin-{desktop,mobile-menu}.png`.

**Known issues:** the mock-mode Playwright admin specs were not re-run in this slice (the running server is a production build with the real API); the new mobile disclosure is covered by the live check above, not by an automated spec yet. Chunking/embedding, agent and LLM sections remain future slices because they need backend surface (U6-U8).

**Gate status:** UI slice delivered for review. No commit was made.

## 2026-12-10 - U3: Chat workspace (responsive)
**Completed:** premium message bubbles with role avatars and right-aligned user turns, a mobile conversation drawer (the conversation panel was previously always stacked above the chat), and a height-aware desktop chat workspace where the message list scrolls and the composer stays visible. Fixed a contrast failure in the conversation list (message count now uses `secondary-foreground`, which meets AA on tinted hover backgrounds).

**Files:** `frontend/src/features/chat/{chat-view,chat-panel,message-list,message-bubble,conversation-sidebar}.tsx`, `docs/PREMIUM_UI_ROADMAP.md`.

**Tests performed (results):**
- `corepack pnpm lint`, `typecheck`, `format:check`, `vitest run` (29 files / 79 tests) - pass; production build - pass.
- Authenticated live check at 1440x900 and 390x844: conversation renders 2 assistant + 5 user messages and 10 source chips; composer visible; **axe 0 violations at both widths**; 0 px horizontal overflow; on mobile the drawer starts hidden, opens on the toggle and collapses after selecting a conversation. Screenshots: `C:\Users\ali.usmanamjad\AppData\Local\Temp\opencode\u3-chat-{desktop,mobile}.png`.

**Known issues:** the chat workspace still uses `max-h-[55vh]` for the message list on mobile by design (keeps the composer reachable); no automated Playwright spec covers the drawer yet.

**Gate status:** UI slice delivered for review. No commit was made.

## 2026-12-10 - LDA corpus acquisition and the permanent website crawler (D-072)
**Completed:** captured the live LDA site (`https://lda.gop.pk`; `www.lda.gov.pk` does not resolve) into `data/websites/` (gitignored): 30 rendered pages (HTML + normalized text + headings) and 39 documents - 34 One Window Application Forms, 3 authority-meeting minutes and 2 tender/notice PDFs - each with URL, heading, bytes and SHA-256 in `manifest.json`. `robots.txt` has no rules and only public pages were fetched. Made the crawler permanent in the application: `app.services.web_corpus.WebCorpusCrawler` is browser-free (httpx, same-host BFS, robots-aware, Inertia `data-page` prop parsing for prose and JS-rendered filename lists) and is exposed as `python -m app.cli crawl-website --url ... [--max-pages] [--download-base]`; the admin endpoint `GET /api/v1/documents/web-captures` reports the manifest in the documents section. Wrote `docs/LDA_CHATBOT_INTEGRATION.md` with the site structure and three integration ways (iframe widget recommended, native API component, hosted assistant page).
**Files:** `backend/src/app/services/web_corpus.py` (new), `backend/src/app/cli.py`, `backend/src/app/api/v1/documents.py`, `backend/src/app/schemas/documents.py`, `backend/tests/unit/test_web_corpus.py` (new), `backend/tests/api/test_documents.py`, `.gitignore`, `DECISIONS.md` (D-072), `docs/LDA_CHATBOT_INTEGRATION.md` (new), `DEVELOPMENT_LOG.md`.
**Tests performed (results):**
- Backend: 8 crawler unit tests (text cleaning, anchors, Inertia filenames and prose, slugs, and a full MockTransport crawl that stores pages, downloads a PDF and writes the manifest) and the 8 documents API tests pass; `ruff check`, `ruff format --check` (171 files) and `mypy` (50 files) pass.
- Live CLI check: `crawl-website --url https://lda.gop.pk/about-us --max-pages 1` captured the page and wrote its manifest.
- Corpus: all 39 document requests returned HTTP 200; totals ~42 MB.
**Known issues:** the crawl is capped at 30 pages, so deeper site sections are not captured yet; the captured corpus is not ingested into the RAG database; the documents-section UI card and the embeddable chat widget are the next slices.
**Gate status:** corpus and permanent crawler delivered. No commit was made.

## 2026-12-10 - X1 web-document ingestion, text extraction and inline processing (D-073)
**Completed:** captured pages and downloaded files now become ordinary documents. `app.services.web_ingest.WebCorpusIngestor` reads `data/websites/manifest.json`, stores each page's normalized text as a `.txt` original and each download as its PDF original through `LocalFileStore.save_stream(..., suffix=...)`, creates a `Document` + `DocumentVersion` with a new nullable `documents.source_url`, writes a `DOCUMENT_DISCOVERED` audit event and enqueues `VALIDATE`; the unchanged `VALIDATE -> EXTRACT -> OCR -> NORMALIZE -> DEDUPE -> CHUNK -> EMBED -> INDEX` pipeline then runs. SHA-256 dedupe per knowledge base makes replays idempotent. Format routing adds `rag.extraction.TextExtractor` (same `PdfExtractor` port, native page text, never OCR'd) composed by `app.services.extractor.CompositeExtractor`, so one processing service handles both formats. Added admin-only `POST /api/v1/documents/web-ingest` (202, `{pages_queued, documents_queued, skipped}`) and an opt-in `PROCESSING_MODE=inline` (`app.services.inline_processing.InlineProcessingQueue`) that drains the same steps on one background thread inside the API for single-node installs; `celery` remains the default and the queue shuts down in the app lifespan. Migration `c3d4e5f6a7b8` adds `documents.source_url`. Frontend: documents-section `WebCaptureCard` (capture summary, file list, KB picker, "Add corpus to library"), website-source links in the grid and detail view, and regenerated OpenAPI types.
**Files:** `backend/src/app/services/web_ingest.py`, `inline_processing.py`, `extractor.py` (new), `backend/src/rag/extraction/text_extractor.py` (new), `backend/migrations/versions/c3d4e5f6a7b8_add_document_source_url.py` (new), `backend/src/app/api/v1/documents.py`, `schemas/documents.py`, `core/config.py`, `main.py`, `workers/providers.py`, `api/deps.py`, `db/models/catalog.py`, `rag/domain/files.py`, `rag/ports/file_store.py`, `backend/tests/unit/test_text_extractor.py`, `test_inline_processing.py` (new), `backend/tests/api/test_documents.py`, `docs/api/openapi.yaml`, `frontend/src/features/documents/web-capture-card.tsx` + `use-web-captures.ts` (new), `document-table.tsx`, `document-detail-view.tsx`, `frontend/src/lib/api/*`, `frontend/src/lib/api/generated.ts`, `DECISIONS.md` (D-073), `README.md`, `TRACEABILITY.md` (FR-WEB-01..03), `docs/LDA_CHATBOT_INTEGRATION.md`, `docs/LOCAL_SOURCE_INVENTORY.md`, `docs/PREMIUM_UI_ROADMAP.md`, `DEVELOPMENT_LOG.md`.
**Tests performed (results):**
- Migration `c3d4e5f6a7b8` applies and downgrades on the disposable `rag_test` database; `alembic check` reports no new upgrade operations and `alembic heads` is `c3d4e5f6a7b8`.
- Unit: `test_text_extractor.py` (native text, page numbering, empty file) and `test_inline_processing.py` (ordering, failure isolation, shutdown) pass; `test_web_corpus.py` gains a BOM/corrupt-manifest case.
- API: `test_web_ingest_registers_pages_and_files_and_is_idempotent` (401 anonymous / 403 user, 409 without a capture, page vs file counts, replay skipped) and `test_web_captures_requires_admin_and_reports_manifest` pass; `test_b7_contract_paths_are_registered` updated to 33 paths.
- Backend: `ruff format --check`, `ruff check` and `mypy` (51 files) pass.
- Frontend: `prettier --check`, `eslint`, `tsc --noEmit` and `next build` pass; Vitest `web-capture-card.test.tsx` 2/2.
- Live: `POST /api/v1/documents/web-ingest` on the real stack with `PROCESSING_MODE=inline` queued 68 documents (27 pages + 39 PDFs + 1 skipped) and the inline queue drove them through every step. Progress and the final per-status counts are in `C:\Users\ali.usmanamjad\AppData\Local\Temp\opencode\web_ingest_evidence.json` (local evidence, not committed).
**Known issues:** OCR of the scanned authority-meeting minutes is slow (one page at a time) and Ghostscript/Tesseract emit repair warnings; near-duplicate captures stop at `REVIEW_REQUIRED` by design (one capture did); the crawler still needs to be run before ingest; the embeddable chat widget and the public LDA knowledge base remain open (U9).
**Gate status:** web-ingestion slice delivered for review. No commit was made; X1 gate approval is still pending.

## 2026-12-10 - LDA Chatbot AI Horizon existing-app audit

**Completed:** audited the actual repository, routes, backend modules, database models, migrations, configuration, tests and control documentation. Added `BASELINE_INVENTORY.md`, `CHANGE_REGISTER.md`, `SPRINTS.md`, `UI_CATALOG.md`, and `REGRESSION_MATRIX.md`. Updated `AUDIT_REPORT.md`, `COMPLETION_PLAN.md`, `README.md`, `PRD.md`, `ARCHITECTURE.md`, `DECISIONS.md`, `TRACEABILITY.md` and `docs/LOCAL_SOURCE_INVENTORY.md` with the adaptation state.

**Owner directions captured:** use a separate reviewer/operations role with a dedicated experience; reuse the existing premium shell and current LDA branding.

**Verified in this audit:** PostgreSQL/pgvector, Redis, `/health`, `/ready`, migration head `c3d4e5f6a7b8`, backend static checks, backend suite against disposable `rag_test`, frontend 81 tests, lint/typecheck/build and live real-document evidence remain the existing baseline. No application code, database, migration or dependency was changed during this planning stage.

**Known inconsistencies recorded:** stale web-source documentation, stale completion-plan status, uncommitted worktree, proposed D-069 timestamp migration, corpus-specific retrieval threshold and the missing public KB/widget.

**Gate status:** audit and blueprint complete for owner review. Implementation waits for approval.

## 2026-12-11 - Sprint 0: verified baseline and safety

**Slice:** Sprint 0 from `SPRINTS.md`; branch `feat/x1-rerun-premium-ui-web-corpus`; baseline commit `a2c1ce3`.

**Completed:** reviewed the uncommitted D-073 web-ingestion slice and the LDA adaptation audit, then committed the whole verified worktree as the reproducible baseline. Replayed the full migration chain on the disposable `rag_test` database (`downgrade base` -> `upgrade head` -> `alembic check`) and re-ran both test suites. Reconciled stale documentation: D-034 is superseded for public capture by D-072; ARCHITECTURE §7/§17/§25 now describe mixed `.pdf`/`.txt` content-addressed originals and the delivered web capture/ingestion path; COMPLETION_PLAN records the active sprint sequence and the verified baseline; README, TRACEABILITY and `docs/LOCAL_SOURCE_INVENTORY.md` were aligned. D-069 was not approved, so no timestamp migration was written.

**Files:** baseline commit `a2c1ce3` (53 files) including `backend/src/app/services/{web_ingest,inline_processing,extractor}.py`, `backend/src/rag/extraction/text_extractor.py`, migration `c3d4e5f6a7b8`, `backend/tests/{api/test_documents.py,unit/test_web_corpus.py,unit/test_text_extractor.py,unit/test_inline_processing.py,eval/test_real_answer_eval.py,eval/lda_answer_cases.json}`, `frontend/src/features/documents/{web-capture-card.tsx,use-web-captures.ts,web-capture-card.test.tsx}`, `docs/api/openapi.yaml`, generated types and the audit/sprint documents. This follow-up commit updates `BASELINE_INVENTORY.md`, `TRACEABILITY.md`, `COMPLETION_PLAN.md` and this log.

**Tests performed (results):**
- `uv lock --check` — pass (129 packages); `uv run ruff check`, `uv run ruff format --check` (183 files) and `uv run mypy` (51 files) — pass.
- `POSTGRES_DB=rag_test uv run alembic downgrade base` -> `upgrade head` -> `check` — pass; head `c3d4e5f6a7b8` and no schema drift.
- `POSTGRES_DB=rag_test uv run pytest -v --junitxml=.pytest-results.xml` — **181 passed, 2 skipped** in 161.94 s; the skips are the opt-in `test_real_answer_eval.py` and `test_real_retrieval_eval.py` harnesses.
- Frontend: `eslint`, `tsc --noEmit`, `prettier --check`, `vitest run` (30 files / **81 tests**) and `next build` (17 routes) — pass.
- Repository state after the baseline commit — clean; no generated `.pytest-results.xml` committed.

**Known issues:** D-069 remains proposed and unimplemented. The real answer eval was added in the baseline but not run (no report exists); it needs a live API and credentials (`REAL_ANSWER_EVAL=1`). Playwright was not re-run in Sprint 0, and live `/ready` was not re-run because Ollama was not running; the prior gate evidence remains the record.

**Gate status:** Sprint 0 is complete. Sprint 1 (reviewer role and portal separation) is implemented and is at the browser-verification gate.

## 2026-12-11 - Sprint 1: reviewer role and operations portal

**Completed:** added the `reviewer` role through migration `e7b8c9d0a1f2`, widened SQL role authorization to share staff document/audit read scope while preserving least-privilege management boundaries, and added `/reviewer` routes for overview, documents, duplicates and audit. Reviewer-only actions include reprocess, retry and duplicate decisions; upload, inbox scan, web ingest, archive, restore, knowledge-base CRUD, user management and API-key management remain admin-only.

**Files:** migration `e7b8c9d0a1f2`, backend reviewer dependencies/routes/tests, reviewer frontend route group/components and mock-role fixtures.

**Fixes during reviewer verification:** applied the reviewer migration to the development database; added reviewer-aware mock login, reviewer fixture data and reviewer Playwright coverage for route guarding, review actions, admin-route blocking and axe checks.

**Verification:** backend Ruff/format/mypy/Alembic checks pass; the full backend suite passes on disposable `rag_test` (185 passed, 2 opt-in skips, including 4 reviewer authz/action tests); migration `e7b8c9d0a1f2` downgrade→upgrade→`alembic check` is clean. Frontend lint/typecheck/build and 88 Vitest tests pass. Reviewer mock Playwright coverage passes 3/3 for the session guard, least-privilege review actions and axe checks. The development database is at migration head `e7b8c9d0a1f2`.

**Known issues:** the real review UI has not yet received a live-backend Playwright run (mock API only). Manual WCAG 2.1 AA validation remains outside automated axe evidence. D-069 remains proposed and unimplemented.

## 2026-12-14 - Sprint 2: public LDA portal

**Completed:** added the `/public` LDA landing page and `/public/privacy` notice in the existing `(public)` route group, plus a branded public header/footer and suggested corpus questions on `/public/chat` (D-079). The landing presents the captured corpus as curated topics with example questions and capture counts (30 pages / 39 downloads / 34 One Window forms), states that only public-KB sources are answerable, exposes no administration or reviewer controls, and links to the assistant only when `NEXT_PUBLIC_PUBLIC_CHAT_ENABLED` is on. Branding adds only `--brand`/`--brand-foreground`/`--brand-accent` tokens; no page was redesigned.

**Files:** `frontend/src/features/public-portal/*`, `frontend/src/app/(public)/public/page.tsx`, `frontend/src/app/(public)/public/privacy/page.tsx`, `frontend/src/app/(public)/layout.tsx`, `frontend/src/features/chat/public-chat-view.tsx`, `frontend/src/components/layout/app-shell.tsx` (optional footer), `frontend/src/app/globals.css`, `frontend/e2e/public-portal.spec.ts`, `backend/tests/api/test_b7_chat.py`.

**Verification:** backend 186 passed / 2 opt-in skips on disposable `rag_test`, including the new public no-evidence short-circuit test (private-only corpus returns `NO_EVIDENCE`, no sources, zero LLM calls). Frontend typecheck, lint, prettier and 32 Vitest files / 92 tests pass; `next build` emits 23 routes including `/public` and `/public/privacy`. Mock Playwright `public-portal.spec.ts` passes 4/4 (no staff links, assistant entry, privacy disclosure, responsive 375/1280 + axe) and `public-chat.spec.ts` passes with the new suggested-question flow.

**Known issues:** the LDA corpus has not been provisioned into a public knowledge base in this environment, so the live public assistant has no corpus to answer from until an admin creates the public KB and runs web ingestion. The landing intentionally shows capture counts, not live database counts. D-069 remains proposed and unimplemented.


## 2026-12-16 - Sprint 3: document operations review queues

**Completed:** finished the Sprint 3 document-operations slice. Backend: reviewer attention queues (`GET /documents/attention/ocr`, `GET /documents/attention/failed-jobs`) group OCR-required/uncertain pages per version and the latest failed attempt per version and step, excluding archived documents; the document detail response carries provenance (web/upload, source URL, original filename, SHA-256, discovered time); duplicate candidate reads include source/matched document IDs and URLs; admin stats count indexed documents through the active version, non-archived OCR pages, pending duplicate candidates and current failed jobs; web ingest re-captures a changed page as a new immutable version on the same document (reported as `updated`) and the inbox scan also consumes `LDA_DOCUMENTS_DIR`; retrieval filters the active version's `INDEXED` status only, so a newer version under review cannot hide already-indexed content; archive/restore/upload audit metadata records status, SHA-256, source URL and version context. Frontend: `SourceProvenance` and `OcrAttentionCard` sections in the admin/reviewer document detail, `AttentionQueues` (OCR + failed jobs) on the reviewer overview, duplicate table links to the source/matched documents with their URLs, and MSW fixtures/handlers for the new queues. An unused per-document OCR attention endpoint that ignored its path parameter and access context was removed.

**Files:** `backend/src/app/api/{deps.py,v1/documents.py}`, `backend/src/app/core/config.py`, `backend/src/app/schemas/{admin,documents,duplicates}.py`, `backend/src/app/services/{admin,document_actions,document_attention,documents,duplicates,vector_store,web_ingest}.py`, `backend/tests/{api/test_b7_chat.py,api/test_document_attention.py,api/test_documents.py,integration/test_b6_retrieval.py}`, `docs/api/openapi.yaml`; `frontend/src/features/documents/{attention-queues,ocr-attention-card,source-provenance}.tsx`, `use-attention-queues.ts`, their tests, `document-detail-view.tsx`; `frontend/src/features/duplicates/{duplicate-manager,duplicate-table}.tsx`; `frontend/src/lib/api/{generated,queries,query-keys,types}.ts`; `frontend/src/mocks/{fixtures.ts,handlers/catalog.ts}`; `frontend/src/app/(reviewer)/reviewer/{page.tsx,duplicates/page.tsx}`; `.env.example`; `TRACEABILITY.md`.

**Verification:** backend `ruff format --check`/`ruff check` clean, `mypy` clean (51 source files, configured `src/rag` target); full suite on disposable `rag_test`: 193 collected, 191 passed, 2 opt-in skips; Alembic `check` clean at head `e7b8c9d0a1f2` (no new migration). Frontend eslint, `tsc --noEmit` and prettier clean; Vitest 35 files / 98 tests; `next build` 23 routes. Mock-mode Playwright `reviewer.spec.ts` + `admin.spec.ts`: 17/17 passed including axe checks.

**Known issues:** the OCR attention card is informational - there is no per-page OCR trigger endpoint, so it points at retry/reprocess instead of offering a fake button. AC-04, AC-06 and AC-14 remain unmarked. D-069 remains proposed and unimplemented. Manual WCAG 2.1 AA review is still outstanding.

## 2026-12-18 - Captured-file status, realtime polling, alphabetical library

**Completed:** the website-capture card now joins each manifest file with its library document by source URL (WebCaptureService) and shows the live document status per file, linked to the document detail. All 39 captured files stay visible, so a document that finished every pipeline stage is shown there as INDEXED instead of the section being a static download list. Document ordering in /documents is now case-insensitive alphabetical by title (stable newest-first tiebreak) instead of newest-first only. Frontend polling while work is in flight dropped from 5 s to 2 s for the document list and detail, the capture summary refreshes while any linked document is non-terminal, and the pipeline stepper renders an INDEXED document as fully succeeded instead of showing leftover PENDING OCR rows.

**Files:** backend pp/api/v1/documents.py, pp/api/deps.py, pp/schemas/documents.py, pp/services/web_captures.py (new), pp/services/documents.py, 	ests/unit/test_web_captures.py (new); docs/api/openapi.yaml; frontend eatures/documents/{web-capture-card.tsx,web-capture-card.test.tsx,use-web-captures.ts,use-documents.ts,use-document-detail.ts,pipeline-panel.tsx,document-manager.tsx}, lib/api/generated.ts.

**Verification:** backend ruff/format/mypy clean; 	est_web_captures.py + 	est_web_corpus.py unit tests pass; 	ests/api/test_documents.py + 	ests/api/test_reviewer.py pass on disposable ag_test (13 passed) after applying the pending 1e2d3c4b5a6 migration to it; the development database is now at migration head 1e2d3c4b5a6. Frontend 	sc/eslint/prettier clean; documents-feature Vitest 7 files / 17 tests pass. Live check: /api/v1/documents/web-captures returns 39 files, all INDEXED with document IDs; the first /api/v1/documents page is alphabetical; public session creation returns 201 with public chat enabled.

**Known issues:** public chat has no PUBLIC knowledge base yet, so it returns the uncertainty response until an admin marks a KB public. The one stuck DISCOVERED document was reprocessed through the admin API.

## 2026-12-18 (follow-up) - LDA documents in the captured-files grid

**Completed:** the captured-files grid now also inventories data/LDA_documents: staged PDFs are matched to their library document by SHA-256 (so their live status shows, or "Not in library"), and already-scanned or uploaded local documents stay visible after the inbox scan consumes their files. Fixed a latent path bug: LDA_DOCUMENTS_DIR was missing from the project-root path resolution, so a server started from ackend/ globbed a different folder than the configured one.

**Files:** backend src/app/core/config.py, src/app/services/web_captures.py, src/app/schemas/documents.py, 	ests/unit/{test_config,test_web_captures}.py, 	ests/api/test_documents.py, 	ests/conftest.py; docs/api/openapi.yaml; frontend eatures/documents/web-capture-card.tsx, lib/api/generated.ts.

**Verification:** ruff/format/mypy clean; 	est_config.py, 	est_web_captures.py and 	est_web_corpus.py pass; 	ests/api/test_documents.py + 	ests/api/test_reviewer.py pass on disposable ag_test (13 passed). Live: /api/v1/documents/web-captures returns 70 entries - 39 website files (all INDEXED), 30 LDA documents (2 matched, 28 not yet in the library) and 1 ingested local document. Frontend tsc/eslint/prettier and the documents Vitest suite pass.

## 2026-12-18 (follow-up) - Per-user knowledge-base grants and pinned chat scope

**Completed:** a user can now be attached to specific knowledge bases. New user_kb_access table (migration c1d2e3f4a5b6) with admin endpoints GET/PUT /api/v1/users/{user_id}/kb-access; regular users only retrieve from their granted KBs (plus intentionally public ones), while admins and reviewers keep full read scope. API keys stay pinned through pi_client_kbs, and the public chatbot can be pinned to specific public KBs with PUBLIC_CHAT_KB_IDS (empty keeps every public KB; the pin only narrows the public scope and can never widen it). The inbox scan now accepts a target kb_id, the Scan button is renamed from "Scan inbox" and sits next to a knowledge-base selector, and the user access dialog edits role, status and KB grants together. Invalid inbox files are quarantined to the rejected folder with their bytes preserved, and one bad file no longer aborts the whole scan: POST /documents/inbox-scan returns {enqueued, rejected}.

**Files:** backend migrations/versions/c1d2e3f4a5b6_add_user_kb_access.py, pp/db/models/auth.py, pp/services/{access,admin,document_actions}.py, pp/api/{deps,v1/admin,v1/documents}.py, pp/schemas/{admin,documents}.py, pp/core/config.py, 	ests/api/{test_kb_access.py (new),test_documents.py,test_admin.py}, 	ests/unit/test_config.py, 	ests/conftest.py; docs/api/openapi.yaml; .env.example; frontend eatures/users/{user-access-dialog,user-manager,use-users,schemas}.tsx, eatures/users/schemas.test.ts, eatures/documents/document-manager.tsx, eatures/documents/use-documents.ts, lib/api/{mutations,queries,query-keys,types,generated}.ts.

**Verification:** ruff/format/mypy clean; API tests on disposable `rag_test` - 	est_kb_access.py plus 	est_documents.py, 	est_admin.py, 	est_auth.py (33 passed) - including grant replacement, admin-only access, unknown-KB rejection and regular-user KB visibility. Frontend 	sc, eslint and 38 files / 108 Vitest tests pass. Live check: login as the local admin, GET /users/{id}/kb-access returned [], PUT granted the Inbox KB and GET confirmed it (grant reverted after the check).

## 2026-12-18 (follow-up) - Documents and chunks explorer on /embedding-chunk-config

**Completed:** added a read-only explorer under the RAG configuration: the left pane lists documents (paginated, status badges, polling while processing) and clicking one shows its stored chunks on the right (seq, page range, character count, expandable full text, paginated). New endpoint `GET /api/v1/documents/{doc_id}/chunks` returns the chunks of the published version (or the newest one) with the same access context as the document detail: foreign or private documents answer 404 for non-staff.

**Files:** backend `app/api/v1/documents.py`, `app/schemas/documents.py`, `app/services/documents.py`, `tests/api/test_documents.py`; `docs/api/openapi.yaml`; frontend `features/admin/{document-chunk-explorer.tsx,use-document-chunks.ts,document-chunk-explorer.test.tsx,embedding-chunk-config.tsx}`, `lib/api/{client,queries,query-keys,types,generated}.ts`.

**Verification:** backend ruff/format/mypy clean; `tests/api/test_documents.py` 11 passed on disposable `rag_test` (including pagination and 404 for a non-granted user). Frontend `tsc`/eslint/prettier clean and the full Vitest suite passes (39 files / 111 tests, 3 of them for the explorer).

## 2026-12-18 (follow-up) - LLM model registry with role/KB assignment

**Completed:** admins can register OpenAI-compatible LLM endpoints (local or cloud) and bind them to a role, optionally narrowed to a knowledge base. Migration `d2e3f4a5b6c7` adds `llm_models` (label, kind, base_url, model, write-only api_key) and `llm_assignments` (role x optional KB, unique per combination via partial indexes). Chat resolves the most specific assignment for the principal's role and the knowledge base of the retrieved evidence; unassigned combinations keep the environment LLM. The LLM adapter now takes an `LlmConnection` so DB-registered models and the env default share one streaming implementation. Admin API: `/llm-models` CRUD and `/llm-assignments` get/put/delete. Frontend: `/admin/llm` page with a model list/dialog and an assignment form, linked from the admin side panel. "Local Qwen 9B" (`qwen3.5:9b-q4_k_m`, Ollama default URL) is registered but unassigned.

**Files:** backend `db/models/llm.py`, `migrations/versions/d2e3f4a5b6c7_add_llm_registry.py`, `schemas/llm.py`, `services/{llm_registry,llm_provider,chat}.py`, `api/{deps.py,v1/{llm,router}.py}`, `db/models/__init__.py`, `tests/api/{test_llm_registry.py,test_b7_chat.py,test_knowledge_bases.py}`, `tests/conftest.py`, `tests/unit/test_b7_llm_provider.py`; `docs/api/openapi.yaml`; frontend `features/llm/*`, `features/admin/navigation.tsx`, `app/(admin)/admin/llm/page.tsx`, `lib/api/{mutations,queries,query-keys,types,generated}.ts`.

**Verification:** backend ruff/format/mypy clean; API + unit suite passes on disposable `rag_test` (174 tests), including registry CRUD, API-key non-disclosure, assignment upsert and resolution precedence (exact KB > role default > environment model). Frontend tsc/eslint/prettier clean; 40 files / 114 Vitest tests pass (3 for the LLM manager). Live check: `GET /llm-models` returned `[]`, `POST` registered `Local Qwen 9B` (`http://localhost:11434/v1`, no key), assignments stayed empty.

## 2026-12-19 - Assignment triples and responsive UI pass

**Completed:** LLM assignment uniqueness is now scoped to the exact (model, role, KB) triple (migration `e3f4a5b6c7d8` replaces the per-(role, KB) indexes): a knowledge base may serve several models and a model several KBs, while re-assigning the same triple is idempotent. Because several models can now match one role/KB pair, chat resolution is deterministic - exact-KB matches first, then the role default, newest assignment first within each group. Responsive pass: the shared dialog content is now adaptive (full-width minus margins on small screens, capped at 90dvh with internal scrolling, tighter padding on phones) so long forms such as user access and LLM model editing stay usable on short screens; the remaining surfaces were audited and already follow responsive conventions (mobile navigation variants in every layout, hidden sidebar below `md`, horizontally scrollable tables, breakpoint-based grids in dashboards, configuration, chat and public pages, and a chat layout that collapses from two columns to one).

**Files:** backend `db/models/llm.py`, `migrations/versions/e3f4a5b6c7d8_llm_assignment_triple_unique.py`, `services/llm_registry.py`, `tests/api/test_llm_registry.py`; frontend `components/ui/dialog.tsx`, `features/llm/llm-model-manager.tsx`.

**Verification:** backend ruff/format/mypy clean; `test_llm_registry.py` passes on disposable `rag_test` including the multi-model-per-KB case and newest-wins resolution; frontend tsc/eslint/prettier clean and 40 files / 114 Vitest tests pass. Live check: re-assigning the existing (Local Qwen 9B, public, Inbox) triple returned the same assignment id instead of a duplicate.

## 2026-12-21 - Retrieval quality, grounding guardrails, semantic cache and FAQs

Branch `feat/retrieval-guardrails-cache` (from `main`).

**Completed:**
- **SKILLS.md:** added "The Four Principles" (think before coding, simplicity first, surgical changes, goal-driven execution) for new and existing features.
- **Grounding guardrails:** sentence-level verifier (`rag/answers/grounding.py`) checks every sentence of an answer for a citation that resolves to a retrieved chunk and for lexical support from the cited text; strict mode drops uncited or unsupported sentences and replaces a fully ungrounded answer with the uncertainty response. Configured by `RAG_STRICT_CITATIONS` and `RAG_CITATION_SUPPORT_THRESHOLD`; unsupported counts are recorded in `retrieval_meta`.
- **Hybrid retrieval:** a generated `tsvector` column + GIN index on chunks gives a keyword channel (`PgVectorStore.search_keyword`) with the same SQL access filters as the dense query; dense and keyword rankings are merged with reciprocal rank fusion (`fuse_candidates`) and then optionally reranked by a lazy-loaded cross-encoder (`CrossEncoderReranker`, `RERANK_ENABLED`/`RERANK_MODEL`/`RERANK_TOP_N`). Honest limitation: the keyword channel is PostgreSQL full-text ranking (`ts_rank_cd`), not a true BM25 index - the pgvector image ships no BM25 extension.
- **Pre-retrieval RBAC filter:** already the contract for the dense path (`Document.kb_id.in_(allowed)`); the keyword path applies the identical filter and both were verified against the live corpus (5 hits for the allowed KB, 0 for a random one).
- **Dense embeddings rebuild:** `python -m app.cli reembed [--confirm]` deletes stored chunk embeddings for indexed versions and rebuilds them with the configured model (dry run by default). Not executed: the corpus is already embedded with the current model.
- **Semantic cache:** Redis-backed answer cache keyed semantically but scoped to the exact retrieved chunk set, so a cached answer can never cross a role or knowledge-base boundary; only GROUNDED answers are stored, TTL and entry cap are configurable (`SEMANTIC_CACHE_*`).
- **FAQ repository:** every answered question is counted per normalized wording (`faqs` table); questions asked `FAQ_MIN_HITS` (3) or more times are listed at `/public/faqs` in a standard expandable FAQ format, with the latest answer and sources.

**Files:** `SKILLS.md`; backend `rag/{answers/{grounding,service},domain/answer,retrieval/service,services/{retrieval,__init__},ports/{reranker,vector_store,__init__}}.py`, `app/{core/config,cli,api/{deps,v1/{documents,public,router}},db/models/{__init__,chat},schemas/{documents,faq},services/{chat,retrieval,vector_store,reranker_provider,faq_cache}}.py`, migrations `f4a5b6c7d8e9` and `g5b6c7d8e9f0`, `tests/unit/{test_grounding,test_hybrid_fusion,test_b7_answer}.py`, `tests/api/test_faq_cache.py`; `docs/api/openapi.yaml`; `.env.example`; frontend `features/{faq/faq-list,public-portal/{content,public-header}}.tsx`, `app/(public)/public/faqs/page.tsx`, `lib/api/{queries,query-keys,types,generated}.ts`.

**Verification:** backend ruff/format/mypy clean (53 source files); API + unit suite passes on disposable `rag_test` (187 tests), including grounding, fusion, FAQ and cache coverage. Frontend tsc/eslint/prettier clean, 40 files / 114 Vitest tests. Live: keyword search on the Inbox KB returns candidates while a random KB returns none; the cross-encoder loads and ranks a relevant chunk above an unrelated one.

**Known issues:** "zero hallucinations / zero data leak" is a guardrail target, not a proof - the verifier is lexical, not entailment-based, and public chat still needs a public KB to answer from. Reranking is enabled in the local `.env`. The re-embedding rebuild was not run.

## 2026-12-22 (follow-up) - ACM-style answer rendering with adjustable text size

**Completed:** assistant answers in the chat now render as an ACM-style paper: serif body at a readable measure with title-style section headings, bullet and numbered lists, and numbered references ([1], [2]…) mapped from the inline chunk citations to the source documents and pages. Raw chunk ids no longer appear in the prose (user text is untouched); uncited sources are not listed as references. An A-/A+ control above the conversation adjusts the answer text size (four steps, persisted per browser). The API keeps the raw citation markers in stored content for provenance and validation.

**Files:** frontend `features/chat/{answer-paper.tsx,answer-paper.test.tsx,message-bubble.tsx,message-bubble.test.tsx,message-list.tsx}`.

**Verification:** `tsc`/eslint/prettier clean; the full Vitest suite passes (41 files / 115 tests), including the paper formatting (headings, lists, reference mapping, no-citation case) and the bubble's citation numbering.

## 2026-12-22 (follow-up) - Multi-step critique and revision of answers

**Completed:** an optional second answer stage (`RAG_CRITIQUE_ENABLED`) drafts the answer, re-checks the draft against the retrieved evidence and streams only the revised, final version; the revision prompt asks for missing context to be added, unsupported claims removed, citations kept and the list of sources used to be indicated. The stage is off by default, pinned off in tests, and enabled in the local environment. Prompt added as `rag/prompts/revise-v1.txt` and wired through `AnswerConfig.critique_prompt`.

**Files:** `backend/src/rag/{domain/answer.py,answers/service.py,prompts/revise-v1.txt}`, `backend/src/app/core/config.py`, `backend/tests/{conftest.py,unit/test_b7_answer.py}`, `.env.example`.

**Verification:** backend ruff/format/mypy clean; the full API + unit suite passes on disposable `rag_test` (200+ tests), including the new critique test proving the draft is buffered, the revision prompt receives the draft and evidence, and only the revision is streamed.

**Known issues:** the critique stage doubles LLM calls per answer, so first-token latency grows; disable with `RAG_CRITIQUE_ENABLED=false` if speed matters more than depth.

## 2026-12-24 - Retrieval recall fixes: OR keyword channel, threshold after rerank, query expansion

**Completed:** diagnosed why two near-identical questions about sunshade/pergola rules returned the no-answer text: with zero chunks retrieved the answer service never calls the LLM. Three fixes: (1) the Postgres full-text channel now ORs terms instead of ANDing them - `plainto_tsquery` output is re-joined with `|` through its text form, so one unknown word (a typo like `paragola`) no longer discards the whole question; (2) when a reranker is configured the dense cosine floor moves out of the pre-fusion stage (`min_score=0` for recall) and relevance is decided by the cross-encoder's own score; (3) config-driven query expansion (`QUERY_SYNONYMS`, canonical term first, plural-tolerant token matching) appends the canonical spelling to both the lexical and embedding query.

**Files:** `backend/src/rag/{retrieval/query.py,services/{retrieval,__init__}.py}`, `backend/src/app/{core/config.py,services/{retrieval,vector_store}.py}`, `backend/tests/unit/test_query_expansion.py`, `.env.example`.

**Verification:** ruff/mypy (strict, rag) clean; full unit suite passes (148 tests) including the new expansion cases; `Settings` parses the local synonym groups.

**Known issues:** the integration keyword test needs a live Postgres+pgvector and was not run here; section-aware chunking and the guided-query chips remain the next task.

## 2026-12-24 (follow-up) - Fan-out retrieval, near-duplicate collapse and rerank floor

**Completed:** live diagnosis against the real corpus showed the sunshade rule was retrievable but buried: the AND keyword channel matched 0 chunks while OR matched 2781, dense scores sat in a flat 0.86-0.88 band, and near-identical regulation copies (2007, draft, 2019) crowded the list. Changes: (1) query fan-out - the question, its 'or' alternatives and a stopword-free variant are retrieved independently and merged with a generalized RRF (`fuse_many`); (2) near-duplicate chunks are collapsed by word-shingle Jaccard before reranking, reusing the existing `NEAR_DUP_*` settings; (3) recall depth for the reranker is now `RETRIEVAL_RECALL_K` (50) with no cosine floor, and `RETRIEVAL_FANOUT_MAX` caps sub-queries; (4) the `RERANK_MIN_SCORE` default of 0.0 silently dropped everything because ms-marco cross-encoder logits are negative even for correct matches (a correct sunshade pair scored -6.9); the local environment now uses -10.0 pending eval calibration.

**Files:** `backend/src/rag/{retrieval/{query,service}.py,services/{retrieval,__init__}.py}`, `backend/src/app/{core/config.py,services/retrieval.py}`, `backend/tests/unit/{test_b6_retrieval,test_query_expansion}.py`, `.env.example`.

**Verification:** ruff/mypy (strict, rag) clean; unit suite passes (155 tests). Live pipeline check on the real corpus: the sunshade 3-ft rule reaches the final top-3 after rerank and the mandatory open-space table is rank 7 of the 10 chunks sent to the LLM.

**Known issues:** the 2007 regulation copy still outranks the 2019 active version (authority preference needs document metadata); `RERANK_MIN_SCORE=-10` is not yet calibrated on the eval set; the section-outline index (guided chips) remains the next task.

## 2026-12-25 - WhatsApp-style chat answers with grouped document sources

**Completed:** replaced the ACM-style serif answer paper and per-chunk source chips with a WhatsApp-style chat renderer: headings, paragraphs, nested/ordered bullets, GFM pipe tables, and accessible fenced `chart` (horizontal bars) and `flow` (vertical steps) blocks. Inline `[chunk-uuid]` markers are stripped from visible prose (raw content stays stored for provenance); sources render once per document in first-appearance order with unique sorted pages (`p. 2` / `pp. 2, 5`) and keep the `Source: <doc>, page <n>` / `pages <n>, <m>` aria labels. Updated `answer-v1/v2` and `revise-v1/v2` prompts to request the chat layout and a citation on every factual sentence, list item, table row, chart bar and flow step (no reference-list boilerplate). Grounding is now Markdown-layout-aware (`rag/answers/layout.py`): headings, fences, table headers/separators and blank lines are structural, not uncited claims, and strict pruning preserves formatting. Also fixed the stale frontend polling test to match the existing `REVIEW_REQUIRED` no-poll behavior from `bf45968`.

**Files:** frontend `src/features/chat/{answer-format.ts,answer-table.ts,answer-content.tsx,source-groups.ts,source-list.tsx,message-bubble.tsx,message-list.tsx,answer-format.test.ts,answer-content.test.tsx,source-groups.test.ts,message-bubble.test.tsx}` (removed `answer-paper.tsx`, `answer-paper.test.tsx`, `source-chips.tsx`), `src/features/documents/status.test.ts`; backend `src/rag/answers/{layout.py,grounding.py,service.py}`, `src/rag/prompts/{answer-v1.txt,answer-v2.txt,revise-v1.txt,revise-v2.txt}`, `tests/unit/{test_grounding.py,test_b7_answer.py}`, `tests/eval/{answer_cases.json,test_answer_eval.py}`; docs `ARCHITECTURE.md`, `DECISIONS.md` (D-080), `PRD.md`, `TRACEABILITY.md`.

**Verification:** backend ruff check (src + tests) and mypy strict (`src/rag`, 55 files) clean; unit + eval suites 163 passed, 2 opt-in skipped (real-corpus evals); frontend `tsc --noEmit`, eslint and prettier check clean; Vitest 44 files / 130 tests pass. Backend restarted on `127.0.0.1:8000` (`GET /health` -> `{"status":"ok"}`).

**Known issues:** the opt-in real-LLM answer eval (`REAL_ANSWER_EVAL=1`) was not run here because it needs login credentials; prompt changes are covered by the deterministic answer eval and prompt-version tests. Retrieval follow-ups remain: `RERANK_MIN_SCORE` calibration, active-version preference for the 2019 vs 2007 regulation, and section-outline indexing for guided chips.
## 2026-12-25 - Knowledge-base click-through to its documents

**Completed:** knowledge-base names and document counts on `/admin/knowledge-bases` now link to `/admin/documents?kb_id=<id>`. The admin and reviewer documents pages await `searchParams`, normalize the single `kb_id` value, and seed `DocumentManager`'s initial filter (keyed by the parameter so navigation resets it); the existing server-side document filter then lists only that knowledge base's documents with the Knowledge base select preselected.

**Files:** frontend `src/features/knowledge-bases/{knowledge-base-table.tsx,knowledge-base-table.test.tsx}`, `src/features/documents/{document-manager.tsx,document-manager.test.tsx}`, `src/app/(admin)/admin/documents/page.tsx`, `src/app/(reviewer)/reviewer/documents/page.tsx`, `e2e/admin.spec.ts`; docs `ARCHITECTURE.md`, `PRD.md`, `DECISIONS.md` (D-081), `TRACEABILITY.md`.

**Verification:** frontend `tsc --noEmit`, eslint and prettier check clean; targeted Vitest 3 files / 5 tests pass (KB table links, initial KB filter, existing KB schema) and full Vitest 46 files / 132 tests pass. Playwright mock click-through spec added; not executed here because the already-running dev server on port 3000 is not in mock mode (test run reached `/login` instead of the mock session). Live API `GET /api/v1/documents?kb_id=<id>` already filters server-side.

**Known issues:** the earlier public-chat confidence badge request remains unimplemented.
## 2026-12-25 - Color-coded confidence level on chat answers

**Completed:** added framework-free `ConfidenceLevel` (`HIGH`/`MEDIUM`/`LOW`) to `RagAnswer` and computed it in `rag.answers.confidence` from the grounding report and evidence level: grounded answers are `HIGH`; uncertain answers with at least one supported sentence are `MEDIUM`; no-evidence, unsupported/uncited, empty-output and extractive/no-answer fallbacks are `LOW`; semantically cached answers are `HIGH` because only grounded answers are cached. Exposed `confidence` through `RagAnswerRead`/SSE `done`, updated `docs/api/openapi.yaml`, regenerated `frontend/src/lib/api/generated.ts`, and extended the Zod stream schema and mock fixture. Each assistant message now renders a visible `Confidence: High/Medium/Low` badge beside the evidence badge using design-token variants (`success`/`warning`/`destructive`), so public chat responses show both evidence and color-coded confidence and color is not the only cue. Updated tests and docs.

**Files:** backend `src/rag/domain/answer.py`, `src/rag/answers/{confidence.py,service.py}`, `src/app/schemas/chat.py`, `src/app/services/{chat.py,chat_mappers.py}`, `tests/unit/test_b7_answer.py`, `tests/eval/{answer_cases.json,test_answer_eval.py}`, `tests/api/test_b7_chat.py`; contract `docs/api/openapi.yaml`; frontend `src/lib/api/{schemas.ts,generated.ts,stream.test.ts}`, `src/features/chat/{types.ts,use-chat.ts,message-bubble.tsx,message-bubble.test.tsx}`, `src/mocks/fixtures.ts`, `e2e/{public-chat.spec.ts,chat.spec.ts}`; docs `ARCHITECTURE.md`, `PRD.md`, `DECISIONS.md` (D-082), `TRACEABILITY.md`, `SKILLS.md`.

**Verification:** backend ruff check (src + tests) and mypy strict (`src/rag`, 56 files) clean; unit + eval 163 passed, 2 opt-in skipped; API `tests/api/test_b7_chat.py` 13 passed against disposable `POSTGRES_DB=rag_test`; frontend `tsc --noEmit`, eslint and prettier check clean; Vitest 46 files / 133 tests pass (including color-coded badge and stream schema assertions).

**Known issues:** persisted authenticated chat history still does not store `evidence_level` or `confidence`, so the badges appear on streamed answers only until a messages migration adds persistence; Playwright specs were updated with confidence assertions but not run against a mock-mode server in this pass. The 46-file Vitest run printed no failures; opt-in real-corpus evals remain skipped.

## 2026-12-25 - Read-only effective RAG configuration page

**Completed:** `/admin/embedding-chunk-config` now reports the effective implemented pipeline read-only instead of editing ineffective overrides. `GET /api/v1/admin/config` returns `Settings`-backed embedding model/dimension, `recursive_character` chunking strategy, chunk size/overlap, ordered separators, retrieval top-K/min score, keyword-search and rerank flags, and LLM provider/model. Removed the `PATCH /api/v1/admin/config` route, `ConfigPatch`, `AdminService` override merge/write path, `ConfigOverride` runtime usage, frontend `updateConfig` mutation/form schema (`features/admin/schemas.ts`) and editable controls; the page shows embedding, chunking policy/separator order, retrieval settings, corpus totals and the existing document chunk explorer with no inputs or save button. Added mock `GET /api/v1/admin/config` fixture/handler and a Vitest read-only regression plus a mock Playwright assertion. Updated OpenAPI/generated types, DECISIONS (D-083), PRD, ARCHITECTURE, TRACEABILITY and FUTURE_CHANGES deliberation status. The legacy `config_overrides` table/model is retained unused pending a migration decision (Q16).

**Files:** backend `src/app/{api/v1/admin.py,schemas/admin.py,services/admin.py,db/models/config.py}`, `tests/api/test_admin.py`; contract `docs/api/openapi.yaml`; frontend `src/features/admin/{embedding-chunk-config.tsx,embedding-chunk-config.test.tsx}` (removed `src/features/admin/schemas.ts`), `src/lib/api/{mutations.ts,generated.ts}`, `src/mocks/{fixtures.ts,handlers/catalog.ts}`, `src/app/(admin)/admin/embedding-chunk-config/page.tsx`, `e2e/admin.spec.ts`; docs `PRD.md`, `ARCHITECTURE.md`, `DECISIONS.md`, `TRACEABILITY.md`, `FUTURE_CHANGES.md`.

**Verification:** backend `ruff check src tests`, strict `mypy`, targeted `ruff format --check` on changed Python files clean; unit+eval 163 passed / 2 opt-in skipped; API `tests/api/test_admin.py` 6 passed on disposable `POSTGRES_DB=rag_test`; frontend `tsc --noEmit`, `eslint .`, `prettier --check .` clean; full Vitest 47 files / 134 tests passed. `pnpm generate:api-types` regenerated cleanly.

**Known issues:** full backend suite run against `rag_test` still has 2 pre-existing failures in `tests/integration/test_b6_retrieval.py` (`test_private_kb_is_excluded_from_regular_user_retrieval`, `test_kb_document_filters_and_no_evidence`) caused by baseline retrieval dedupe/KB visibility behavior in untouched files, not this change; Playwright mock spec was updated but not executed because the local dev server on port 3000 is not in mock mode; legacy `config_overrides` table remains unused pending Q16.

## 2026-12-26 - Mock-mode signing fix, KB embedding cascade check, local run

**Completed:** fixed `src/mocks/handlers/auth.ts` so its mirrored/cookie access token is JWT-shaped with a future `exp`, matching `src/proxy.ts`'s UX guard (`fixture-access` was rejected and redirected mock sign-in back to `/login`). With this fix, the Playwright mock assertion for `/admin/embedding-chunk-config` passes; full mock E2E had 25 passed / 21 pre-existing unrelated failures (LDA branding, medallion axe violation, chat UI) and 4 skipped. Confirmed KB deletion already removes all related pgvector embeddings through DB `ON DELETE CASCADE` (`knowledge_bases` → `documents` → `document_versions` → `chunks` → `chunk_embeddings`) and added `test_deleting_kb_deletes_its_embeddings_only` proving the deleted KB's embeddings are removed while another KB's embeddings remain. No production schema or retrieval change was made: embeddings live in a single shared `chunk_embeddings` table/index, scoped by `kb_id` in SQL; physical per-KB vector store separation remains an open design question. Restarted Docker Compose postgres/redis, backend uvicorn on `127.0.0.1:8000`, and frontend Next dev on `127.0.0.1:3000` in live (non-mock) mode; provisioned a local-only admin account via `create-admin` semantics for interactive sign-in (no credentials committed).

**Files:** frontend `src/mocks/handlers/auth.ts`; backend `tests/api/test_knowledge_bases.py`; docs `TRACEABILITY.md`, `DEVELOPMENT_LOG.md`.

**Verification:** `test_deleting_kb_deletes_its_embeddings_only` 3 passed in `tests/api/test_knowledge_bases.py` on disposable `POSTGRES_DB=rag_test`; `uv run ruff check`/`format` clean on changed test; frontend `tsc --noEmit`, `eslint .`, `prettier --check .`, Vitest 47 files / 134 tests clean; Playwright `mock chunk configuration page is informational only` passed; real `/api/v1/auth/login` returned 200.

**Known issues:** full mock E2E still has 21 pre-existing failures unrelated to the embedding config page; physical per-KB vector collections/tables are not implemented and require an approved design decision before any migration.