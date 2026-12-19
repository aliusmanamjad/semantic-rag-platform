# Implementation Sprints

Sprints start only after owner approval of the change plan. Each sprint ends at a gate and must preserve the existing architecture.

**Status 2026-12-16:** Sprint 0 executed and closed at baseline commit `a2c1ce3`. Sprint 1 (reviewer role and portal separation) and Sprint 2 (public LDA portal) are implemented, verified and accepted by the owner; public-KB corpus provisioning remains deployment work. Sprint 3 (document operations) is implemented and verified (attention queues, provenance, duplicate context, corrected stats, active-version retrieval contract) and awaits owner acceptance at its gate; its UI/backend checks are recorded in `DEVELOPMENT_LOG.md`.

## Sprint 0 - Baseline and safety

- Commit or isolate the current worktree.
- Reconcile stale PRD, architecture and completion documents.
- Implement D-069 only if approved.
- Verify migration up/down/re-up.
- Re-run backend and frontend suites with a disposable test database.

**Deliverable:** reproducible baseline and no hidden dirty work.

## Sprint 1 - Role and portal separation

- Add `reviewer` role if the migration and authz matrix approve it.
- Separate navigation and route guards for public, user, reviewer and admin experiences.
- Add reviewer-only duplicate/document/audit workflows.
- Preserve existing `admin` and `user` behavior.

**Acceptance:** anon/user cannot access reviewer/admin routes; reviewer can use only approved operations; admin retains full access.

## Sprint 2 - Public LDA portal

- Reuse the existing auth/public shell and LDA visual identity.
- Make public chat public-KB-only.
- Present the captured LDA corpus through a public landing or chat entry.
- Add privacy and cloud-provider notice.

**Acceptance:** public user isolation, public KB enforcement, no evidence/LLM short-circuit, responsive and axe-clean.

## Sprint 3 - Document operations

- Improve document review, archive/restore, reprocess/retry and source provenance.
- Add purge/replace only behind an explicit destructive-action decision.
- Reconcile source-link and processing state behavior.
- Surface duplicate and OCR attention queues to the reviewer role.

**Acceptance:** no unauthorized retrieval, immutable originals, no early INDEXED, audited lifecycle actions.

## Sprint 4 - User management

- Implement user create/delete/deactivate, role change and explicit grants if in release scope.
- Prevent self-escalation and unsafe last-admin removal.
- Audit every change.

**Acceptance:** complete anon/user/admin/reviewer authz matrix and 404 behavior for foreign resources.

## Sprint 5 - Chat operations and FAQs

- Add transcript list/filter/detail.
- Add approved-answer and FAQ capture workflow.
- Define public FAQ serving and chat eligibility.
- Add retention and redaction controls.

**Acceptance:** SQL-scoped review, privacy approval, no PII/log leakage, FAQ promotion audit.

## Sprint 6 - LLM management

- Add LLM registry and secured credentials.
- Add task assignment for chat, rewrite and future extraction tasks.
- Add health probe, revoke/remove and audit.

**Acceptance:** credentials never returned, provider calls stop on stream start, model changes remain eval-gated.

## Sprint 7 - Widget and deployment

- Build embeddable public chat route and optional external script.
- Add CSP/frame/cors/origin controls and public KB allow-list.
- Add production Compose services or a deployment contract.
- Verify TLS, secrets, backups and monitoring.

**Acceptance:** external page isolation, public-only retrieval, no auth/admin cookie leakage, deployment health.

## Deferred

- Embedding/chunk/retrieval runtime controls
- MCP and agent schemes
- External database source connectors
- Cross-user transcript access beyond the reviewed chat-management scope

