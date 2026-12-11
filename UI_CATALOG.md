# UI Catalog

## Existing routes and disposition

| Page | Keep | Minimal-change improvement |
|---|---|---|
| `/login` | Yes | Retain premium shell; verify LDA identity |
| `/register` | Yes | Align with premium auth shell |
| `/public/chat` | Yes | Add LDA public portal entry and branding |
| `/dashboard` | Yes | Refocus on user actions; avoid duplication with admin dashboard |
| `/chat` | Yes | Keep as authenticated/internal chat |
| `/api-info` | Yes | Retain for developers and API clients |
| `/admin` | Yes | Rename navigation conceptually to administration; add approved review shortcuts |
| `/admin/knowledge-bases` | Yes | Preserve CRUD and access badges |
| `/admin/documents` | Yes | Keep; improve source badges, status and bulk attention indicators |
| `/admin/documents/[doc_id]` | Yes | Preserve provenance; make reviewer-safe fields visible |
| `/admin/duplicates` | Yes | Keep and add source/content duplicate context |
| `/admin/users` | Yes | Add full CRUD only after authz contract approval |
| `/admin/audit` | Yes | Keep; extend filters and reviewer visibility rules |
| `/admin/api-keys` | Yes | Keep admin-only |
| `/design-system` | Yes | Expand only for portal/reviewer tokens and components |

## Proposed experience separation

### Public portal

- Existing `/public/chat` becomes the public chat surface.
- A public landing/entry screen may wrap existing public chat rather than replacing it.
- Public navigation must expose no administration or reviewer controls.

### Internal administration portal

- Existing `/admin/*` remains the admin experience.
- Admin-only features: platform config, users, API keys, KB CRUD, audit and final document management.

### Reviewer and operations portal

- Reuse existing `(admin)` layout and shadcn primitives.
- Proposed routes should be under a reviewer-safe route group, not mixed with admin-only components.
- Initial scope: document status, duplicates, OCR attention, processing failures, source corpus and chat review.

## Branding

The owner-directed baseline is to preserve the existing premium shell and current LDA branding. LDA-specific improvements should change semantic design tokens and brand assets only, not redesign every page.

## UI risks

- Route names do not communicate reviewer separation.
- Existing role navigation is backend-guarded but UX role behavior is currently limited to admin/user.
- Public chat config may remain disabled unless environment and public KB are intentionally configured.
- Live visual checks exist for premium pages, but manual WCAG and cross-browser review remain incomplete.

