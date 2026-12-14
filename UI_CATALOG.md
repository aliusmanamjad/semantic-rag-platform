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
| `/reviewer` | Implemented | Review overview with processing totals and shortcuts |
| `/reviewer/documents` | Implemented | Read all KBs/documents; reprocess/retry; no upload/scan/archive |
| `/reviewer/documents/[doc_id]` | Implemented | Versions, jobs, extractions, provenance; no archive/restore |
| `/reviewer/duplicates` | Implemented | Approve/reject duplicate candidates |
| `/reviewer/audit` | Implemented | Read-only audit log with filters |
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

- Implemented (D-078) in the `(reviewer)` route group: `/reviewer` overview, `/reviewer/documents`, `/reviewer/documents/[doc_id]`, `/reviewer/duplicates`, `/reviewer/audit`.
- Reuses the existing shell and document/duplicate/audit feature components in reviewer mode; hides upload, inbox scan, web ingest, archive/restore and KB/user/API-key management.
- Reviewer controls are capability-aware in the shared components (`mode`, `basePath`, `canManageArchive`, `readOnly`); the client `RoleGuard` is UX-only.
- Initial scope delivered: document status, duplicates, processing failures (retry), source corpus read, audit visibility. OCR attention queue and chat review remain later sprints.

## Branding

The owner-directed baseline is to preserve the existing premium shell and current LDA branding. LDA-specific improvements should change semantic design tokens and brand assets only, not redesign every page.

## UI risks

- Route names do not communicate reviewer separation.
- Existing role navigation is backend-guarded; the reviewer UX guard is implemented but is not an authorization boundary.
- Public chat config may remain disabled unless environment and public KB are intentionally configured.
- Live visual checks exist for premium pages, but manual WCAG and cross-browser review remain incomplete.

