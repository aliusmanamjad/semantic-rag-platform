# Premium UI roadmap

v0.1 · 2026-12-09 · Status: **Proposed slice sequence. One slice at a time, each responsive (mobile-first) and axe-clean. Owner approval per slice.**

This records the owner's 2026-12-09 UI request and keeps it inside the existing gate discipline: the X-gate order (`COMPLETION_PLAN.md` §5) is unchanged, and a UI slice does not authorize the next X package. Every slice must work at mobile widths (verified at 390 px), have loading/empty/error states, keep `Server Components` by default, use shadcn primitives and design tokens only, and add tests (Vitest and, where a flow exists, Playwright).

## Delivered

| ID | Slice | Evidence |
|---|---|---|
| U1 | Premium auth shell + sign-in page (responsive two-panel design, theme toggle, skip link, flat premium form). | `DEVELOPMENT_LOG.md` (2026-12-09); axe 0 violations at 1440 px and 390 px; 0 px horizontal overflow. |
| U2 | Admin dashboard + navigation shell: grouped sidebar (Workspace / Library / Administration), mobile menu drawer, premium stats with pipeline coverage and needs-attention cards, quick actions. | `DEVELOPMENT_LOG.md` (2026-12-10); axe 0 violations at 1440 px and 390 px; 0 px overflow; 10 nav links in both the sidebar and the mobile menu. |
| U3 | Chat workspace + conversation management: avatar message bubbles, user/assistant alignment, mobile conversation drawer, height-aware desktop workspace with pinned composer. | `DEVELOPMENT_LOG.md` (2026-12-10); axe 0 violations at 1440 px and 390 px; 0 px overflow; drawer opens/closes; composer visible. |
| U4 (partial) | Documents section: website-corpus card (capture summary, file list, knowledge-base picker, "Add corpus to library") and website-source links in the documents table. | `DEVELOPMENT_LOG.md` (2026-12-10); Vitest `web-capture-card.test.tsx`; `eslint`/`tsc`/`prettier`/`next build` clean. |

## Proposed (in order)

| ID | Slice | Scope | Dependencies |
|---|---|---|---|
| U4 | Documents management | Library table/cards, upload, detail with versions/jobs/extraction, archive/restore, duplicate review; mobile layout. | Existing B2-B6 APIs. |
| U5 | Users and knowledge bases management | User role/edit, KB CRUD and grants, audit trail; mobile tables become stacked cards. | Existing admin APIs. |
| U6 | Chunking & embedding inspector | Read-only chunk browser per version, embedding model/dimension/count health, re-embed action; needs backend read endpoints and an admin route. | New backend endpoints + DECISIONS entry. |
| U7 | LLM management | Provider/model settings, reasoning effort, health/ready probe, timeouts; secrets are never returned (write-only). | New backend settings API + DECISIONS entry; restart or hot-reload policy. |
| U8 | Agent management | Agent definitions, prompts, tools and runs; this is the separate `FR-AGT` track. | Design decision first (agent scheme, MCP). |
| U9 | Embeddable chat for lda.gov.pk | Public/embed chat widget; CORS/allow-list, rate limits and a public API contract. Website corpus ingestion already exists (D-072/D-073). | Public chat hardening, security review. |

## Rules

- No ad-hoc colors: extend the token set in `globals.css` if a premium design needs a new token, and update the design-system page.
- Mobile is a requirement, not a follow-up: each slice is verified at 390 px with no horizontal overflow and with every control reachable.
- Accessibility is evidence, not a claim: axe must be clean per slice; a manual WCAG pass is still a separate exercise.
- A slice that needs new backend surface (U6-U9) starts with the API contract + DECISIONS entry, then backend, then UI.
