# Frontend-first build plan

v0.2 · 2026-12-06 · **Accepted; F0–F7 complete; backend B1–B7 complete and B7 accepted. D-052 live-chat end-to-end verification complete; next task requires approval (D-031/D-052/D-066)**

Sequencing note: PRD/TRACEABILITY place the UI in Phase 8 and the backend foundation in Phase 1. This plan deliberately builds the frontend first, as requested. It does **not** change backend scope: every screen is wired to the future `/api/v1` contract only, and no retrieval/processing logic is implemented in the frontend.

## 1. Current state (verified)

- Root documentation remains authoritative; `frontend/` contains the F0–F7 implementation, lockfile, tests, and dev-only MSW fixtures. F7 hardening is complete (D-066).
- `backend/` contains the uv-managed Python 3.12 app (`src/rag`, `src/app`), Alembic migrations and a runnable API/worker (B1–B7). B7 implements LLM/chat generation, SSE, persistence, public sessions and API keys; its gate was accepted on 2026-11-29. D-052 live-chat end-to-end verification (3/3 mock-off Playwright specs) and D-036 refresh rotation/reuse detection are complete; F7 (D-066) is the most recent approved task.
- `docker-compose.yml` is Phase 0 infrastructure only (postgres+pgvector, redis, optional ollama). API, migration, worker, beat and frontend Compose services remain unimplemented.
- Open decisions OD-01…OD-10 are unchanged; OD-06 (registration), OD-05 (public chat limits), OD-04 (retention) affect UI copy/visibility, not architecture.

## 2. Tech stack (confirmed from docs + registry check on 2026-11-28)

| Layer | Choice | Source / version |
|---|---|---|
| Framework | Next.js App Router, React | `next@16.4.6`, `react@19.3.1` (pin exact in `package.json`) |
| Language | TypeScript strict | `typescript@5.9.3` (TS 7 rejected by `typescript-eslint`; D-023) |
| Styling | Tailwind CSS v4 + shadcn/ui + Lucide + `next-themes` | `tailwindcss@4.3.5`, `lucide-react@1.83.0`, `next-themes@0.4.6` |
| Server state | TanStack Query | `@tanstack/react-query@5.108.4` |
| Forms / validation | React Hook Form + Zod | `react-hook-form@7.92.0`, `zod@4.6.7`, `@hookform/resolvers@7.0.9` |
| API types | `openapi-typescript` from a hand-authored v1 contract | `openapi-typescript@7.13.0` |
| Tests | Vitest + RTL, Playwright, MSW (dev/test only) | `vitest@5.1.2`, `@playwright/test@1.65.1`, `msw@3.0.8` |
| Lint/format | ESLint + Prettier | `eslint@9.39.5` (Next lint plugins declare `<=9`; D-023), `prettier@3.10.1` |
| Package manager | pnpm via Corepack (D-015) | Corepack 0.34.6 present; global shims cannot be installed on this machine (`EPERM` on `C:\Program Files\nodejs`) → invoke `corepack pnpm`; `packageManager: pnpm@12.23.0` pinned |
| Runtime | Node LTS | local Node v24.14.1 |
| Proxy | `next.config.ts` rewrite `/api/*` → `BACKEND_INTERNAL_URL` | D-004; auth via httpOnly cookies, no tokens in `localStorage` |

Backend stack (unchanged, for context): Python 3.12 + uv, FastAPI/Pydantic v2, SQLAlchemy 2 + psycopg3, Alembic + PostgreSQL/pgvector, Celery + Redis, PyMuPDF/OCRmyPDF/Tesseract, sentence-transformers, OpenAI-compatible LLM. Local Python was 3.10.2 at planning time; backend now uses uv-managed Python 3.12 (B1).

## 3. Hard rules that shape the build

- Frontend talks **only** to `/api/v1` through `frontend/src/lib/api`; no retrieval, chunking, or auth logic in the UI (ARCHITECTURE §3, §5; SKILLS §1).
- Types generated from OpenAPI; ORM objects never cross a boundary; no `any` (AGENTS §4, §8).
- Server Components by default; `"use client"` only for interactive islands (forms, streamed chat, query providers).
- Route groups `(auth)`, `(public)`, `(app)`, `(admin)`; client route guards are UX only, backend re-authorizes everything (NFR-SEC-01).
- Every view has loading, empty, and error states; `aria-live` for streaming (SKILLS §2).
- No fake success: upload shows backend status only; no "processed/indexed" until the API says so (FR-UI-02, AGENTS §18).
- No secrets in `NEXT_PUBLIC_*`; mock mode is a non-secret dev flag, off by default, with a visible banner, and unreachable in production builds.
- Design tokens only — no ad-hoc colors/spacing in components (SKILLS §2).
- Lint, `tsc`, Vitest, and Playwright must be clean before each gate; lockfile committed.

## 4. Proposed API contract (source of truth for the UI)

Hand-authored `docs/api/openapi.yaml` in F1, generated `frontend/src/lib/api/generated.ts`, and kept as the provisional contract the backend implemented in B-packages B1–B7 (D-031). All 30 registered backend paths now exist, including D-036 `/auth/refresh`; full generated-contract agreement remains an open verification item and is not claimed here.

| Area | Endpoints the UI consumes |
|---|---|
| Auth | `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me` |
| Knowledge bases | `GET|POST /api/v1/knowledge-bases`, `GET|PATCH|DELETE /api/v1/knowledge-bases/{kb_id}` |
| Documents | `GET /api/v1/documents`, `POST /api/v1/documents` (multipart), `GET /api/v1/documents/{doc_id}`, `GET /api/v1/documents/{doc_id}/versions`, `GET /api/v1/documents/{doc_id}/jobs`, `POST /api/v1/documents/{doc_id}/reprocess`, `POST /api/v1/documents/{doc_id}/retry`, `POST /api/v1/documents/inbox-scan` |
| Duplicates | `GET /api/v1/duplicates`, `POST /api/v1/duplicates/{candidate_id}/decision` |
| Admin | `GET /api/v1/admin/stats`, `GET /api/v1/users`, `PATCH /api/v1/users/{user_id}`, `GET /api/v1/audit-logs` |
| Chat | `GET|POST /api/v1/conversations`, `GET|PATCH|DELETE /api/v1/conversations/{conversation_id}`, `GET /api/v1/conversations/{conversation_id}/messages` |
| RAG | `POST /api/v1/rag/chat` (SSE: `token`, `sources`, `done`, `error`) |
| Public | `POST /api/v1/public/sessions`, `POST /api/v1/public/chat` (SSE); gated by `PUBLIC_CHAT_ENABLED` |
| API clients | `GET|POST /api/v1/api-clients`, `DELETE /api/v1/api-clients/{client_id}` |
| Ops | `GET /health`, `GET /ready` (outside `/api/v1`) |

Uniform error body `{"error":{"code","message","request_id"}}`; pagination `limit`/`offset`; Zod validation at the API boundary.

## 5. Work packages (one at a time, gate after each)

### F0 — Tooling & project bootstrap
**Goal:** runnable empty Next.js app with clean checks.
**Files:** `frontend/package.json`, `pnpm-lock.yaml`, `tsconfig.json`, `next.config.ts`, `eslint.config.mjs`, `.prettierrc*`, `postcss`/Tailwind config, `frontend/.env.example`, `vitest.config.ts`, `playwright.config.ts`, `src/app/layout.tsx`, `globals.css`, `src/lib/utils.ts`.
**Actions:** `corepack enable pnpm`; pin exact dependency versions; enable TS strict + `noUncheckedIndexedAccess`/`noImplicitAny`; add scripts `dev`, `build`, `lint`, `typecheck`, `test`, `test:e2e`; configure `/api` rewrite from `BACKEND_INTERNAL_URL`; add npm scripts for `openapi-typescript`.
**Tests:** `pnpm lint`, `pnpm typecheck`, `pnpm test` (smoke), `pnpm build`.
**Exit:** app boots at :3000; no `any`; lockfile present.

### F1 — API contract + typed client + dev mocks
**Goal:** all UI data access flows through one typed client.
**Files:** `docs/api/openapi.yaml`, `src/lib/api/generated.ts` (generated, not hand-edited), `client.ts`, `schemas.ts`, `queries.ts`, `query-keys.ts`, `src/mocks/*`.
**Actions:** define schemas + endpoints in §4; generate types; typed `fetch` wrapper (same-origin cookies, uniform error mapping, `request_id`, timeouts, Zod parse); TanStack Query provider; MSW handlers gated by `NEXT_PUBLIC_API_MOCKING` (default `false`, production build fails/ignores it, visible "Mock API — no real documents" banner); mock upload stays in a processing state until a real backend exists.
**Tests:** vitest for error mapping/query keys + client unit tests; Playwright smoke with mocks on.
**Exit:** no component imports `fetch` directly; mock banner visible only in mock mode; `ARCHITECTURE §5/§14` updated with the contract location.

### F2 — Design system & app shells
**Goal:** premium, consistent, responsive chrome.
**Files:** `src/components/ui/*` (shadcn primitives: button, card, input, textarea, select, dialog, dropdown-menu, table, badge, skeleton, tabs, toast, separator, tooltip), `src/components/layout/{app-shell,sidebar,topbar,page-header,states}.tsx`, providers (Query, theme).
**Actions:** CSS-var token palette, typography via `next/font`, radius/shadow/spacing tokens, light/dark via `next-themes` with hydration-safe mounted check; skeleton/empty/error components; `not-found.tsx`, `error.tsx`.
**Tests:** vitest+RTL for shared components; axe on core shell; visual check at 375/768/1280 px.
**Exit:** token file + component catalogue; no hard-coded colors; FR-UI-04, FR-UI-05 (core) partially met.

### F3 — Authentication flows
**Goal:** login/register/logout + session bootstrap.
**Files:** `src/app/(auth)/login/page.tsx`, `(auth)/register/page.tsx`, `src/features/auth/*`, `src/hooks/use-session.ts`, `src/proxy.ts` (Next 16 replacement for the deprecated `middleware.ts`, UX redirect only).
**Actions:** RHF+Zod forms, generic auth errors, `me` query for session, cookie-based logout, route-group layouts for guest vs authenticated; registration visibility driven by `NEXT_PUBLIC_REGISTRATION_ENABLED` (OD-06 assumption).
**Tests:** vitest form validation + error mapping; Playwright login/logout/registration-validation.
**Exit:** FR-AUTH-01 UI done; no token stored client-side; guards documented as UX-only.

### F4 — User app + chat
**Goal:** grounded chat UI with citations and streaming.
**Files:** `(app)/layout.tsx`, `(app)/dashboard/page.tsx`, `(app)/chat/page.tsx`, `src/features/chat/*`, `src/lib/api/{stream,mutations,schemas}.ts`, `(public)/layout.tsx`, `(public)/public/chat/page.tsx` (D-027: `/public/chat`, not `/chat`).
**Actions:** collapsible conversation sidebar with create/rename/delete; message list with citation chips (doc name + page), copy answer, evidence indicator; SSE parser over `ReadableStream` with abort, `aria-live`, loading/empty/error/partial states; title from first question (backend-owned, emulated in mocks); public chat gated by `NEXT_PUBLIC_PUBLIC_CHAT_ENABLED` (D-022/D-027), session-scoped in memory, clearly marked as public.
**Tests:** vitest SSE parser (token/sources/done/error, malformed, abort), chat forms/errors/citation rendering, and error mapping; Playwright mocked chat stream/error/stop/title, public session bootstrap, axe, and mobile fit; mock-off flag gate. Routes follow D-027; SSE literals follow D-028; no KB selector/persisted public history follows D-029.
**Exit:** FR-CHT-01…05 client side, FR-UI-03 met; no retrieval logic in UI.

### F5 — Admin core: dashboard, KBs, documents, duplicates
**Goal:** curation screens with truthful processing status.
**Files:** `(admin)/layout.tsx`, `(admin)/admin/page.tsx`, `admin/knowledge-bases/*`, `admin/documents/*`, `admin/duplicates/*`, `src/features/{admin,knowledge-bases,documents,duplicates}/*`.
**Actions:** stats cards/recent activity (FR-ADM-01); KB CRUD with access-level badges (FR-KB-01); document library filters/pagination, upload drag-drop with size/type client validation, per-document status/jobs/errors detail, reprocess/retry, inbox scan trigger (FR-ING-01, FR-ING-03, FR-ING-08); duplicate candidate list with approve/reject and decision history (FR-DUP-04/05). Poll real status; never show success before backend confirms.
**Tests:** vitest for status→label mapping, upload validation, KB/decision schemas, admin error mapping and mutation bodies; Playwright upload flow with a processing-state mock, KB CRUD, document detail, duplicate decision/history, axe and admin guard UX test.
**Exit:** FR-UI-02 met; all statuses from the 15-state lifecycle render sensibly. **Status: done (F5).** Upload stays non-terminal until the API confirms it; FR-DUP-05 is limited to current status plus audit events because the contract has no per-decision history endpoint (D-030).

### F6 — Admin management & integration info
**Goal:** users, audit log, API keys, API info.
**Files:** `(admin)/admin/users/*`, `(admin)/admin/audit/*`, `(admin)/admin/api-keys/*`, `(app)/api-info/page.tsx`, `src/features/{users,audit,api-keys}/*`, `src/components/layout/pagination.tsx`.
**Actions:** user list/role change/deactivate (FR-ADM-02), audit log table with action/target filters backed by SQL filters (FR-ADM-03), hashed-key create/revoke UI showing the key once (FR-API-02), OpenAPI link + integration copy and the NFR-PRV-04 cloud-LLM notice (FR-API-03, NFR-PRV-04). Nav links added to the admin sidebar and workspace nav; `/openapi.json` proxied to the backend.
**Tests:** Vitest user schema/table (self-edit disabled), audit table (system actor), API-key table (revoked state) and F6 page-schema parsing; backend API test asserts `action`/`target` audit filters return only matching rows and zero on no match. Browser role-change and key-create/revoke Playwright flows were added in F7 and pass.
**Exit:** all FR-UI-01 pages exist. **Status: done (F6).** F7 hardening (axe, full Playwright suite, query invalidation audit) is complete below.

### F7 — Hardening, integration readiness & documentation
**Goal:** evidence that the frontend is ready for the backend phases.
**Actions:** axe/WCAG 2.1 AA pass on core flows, query-key invalidation audit, error boundaries, retry policies, `pnpm lint`/`typecheck`/`test`/`build` clean, Playwright suite green; update `ARCHITECTURE.md` §5/§14, `DECISIONS.md`, `TRACEABILITY.md` (FR-UI rows, AC-09/AC-10/AC-11/AC-12 where UI contributes), `DEVELOPMENT_LOG.md`; record that browser E2E must now be run against the completed backend instead of MSW-only fixtures.
**Delivered (2026-12-06, D-066):** transient-only query retries (`shouldRetryQuery`: network/408/425/429/5xx once, never 4xx); query-key roots for users, audit logs, documents, duplicates and conversations so mutations invalidate every filter variant plus `admin/stats` and `audit-logs`; `global-error.tsx` and `(public)/error.tsx`; existing boundaries switched to the Next 16.3+ `retry` prop; F6 role-change (including self-edit disabled), API-key create/revoke and axe coverage for `/admin/users`, `/admin/audit`, `/admin/api-keys` and `/api-info`; mocks now hold multiple users and mutate role/keys so browser flows prove invalidation.
**Tests:** Vitest `retry.test.ts`, `query-keys.test.ts` (79/79); Playwright mock suite 36 passed / 4 skipped (3 live-chat behind `LIVE_CHAT_E2E=1`, 1 public-flag-off), including axe on core and admin flows; `eslint`, `tsc`, `prettier --check` and `next build` (17 routes) clean.
**Exit:** F7 is complete. Live-backend Playwright remains opt-in (`LIVE_CHAT_E2E=1`, MSW off) and was not rerun in this slice; automated axe is not a claim of full manual WCAG 2.1 AA conformance. The next task requires a new approval.

## 6. Testing strategy

- **Unit (vitest + RTL):** API client/error mapping, SSE parser, validation schemas, status mappings, shared components, hooks.
- **E2E (Playwright):** login/logout, upload (processing state), chat streaming + citations, admin guard redirects, duplicate review.
- **Mocks:** MSW only under `NEXT_PUBLIC_API_MOCKING=true` (or `=1`) in dev/test; never in production; mock responses are contract fixtures, not claims of real processing.
- **Complete (F7):** axe checks across core, chat, public-chat and admin-management flows; the full mock Playwright suite (36 passed, 4 intentionally skipped) and the F6 role-change/API-key flows. Backend retrieval landed in B6 and grounded generation/answer eval in B7; the real authz matrix and ingestion through `DEDUPE` are implemented and tested in B2–B4. Most Playwright specs use MSW; D-052 added three mock-off live-chat specs against the backend with deterministic fixtures, and they remain opt-in behind `LIVE_CHAT_E2E=1`.

## 7. Risks / items needing approval

1. Sequence change (frontend before backend) and provisional contract in §4 — see D-020.
2. MSW dev mocks vs waiting for a real backend — see D-021.
3. OD-06: UI assumes open registration is configurable; OD-05: public chat page is config-gated; OD-04: no retention UI in MVP.
4. Local environment: `corepack enable` fails with `EPERM` (Program Files is not writable), so use `corepack pnpm`; Node 24 is newer than "Node LTS" in README (acceptable, but pin in CI); Docker daemon and Compose health were verified in B0; backend runs on uv-managed Python 3.12.
5. Version compatibility: resolved in F0 — TypeScript pinned to 5.9.3 and ESLint to 9.39.5 (D-023); `pnpm peers check` reports no issues. Node 24.14.1 + jsdom 27.4.0 are used because jsdom 31 requires Node ≥24.15.

## 8. Definition of done (each F-task)

Requirement IDs identified · files scoped to `frontend/` (plus contract/docs when noted) · tests written and passing · `pnpm lint` + `pnpm typecheck` clean · no `any`, no secrets, no ad-hoc tokens, no fake success states · docs/DECISIONS/TRACEABILITY/DEVELOPMENT_LOG updated · app still boots · known issues recorded, none hidden.
