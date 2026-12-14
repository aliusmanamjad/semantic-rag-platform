# Change Register

No implementation work is authorized by this audit. Items below are proposed minimum-change slices.

| ID | Requirement | Necessity | Impact | Category | Scope | Approval |
|---|---|---|---|---|---|---|
| CH-01 | LDA-PORTAL-01 Public portal | Mandatory | High | TWEAK / EXTEND | Public shell, public chat, public KB, LDA branding | Implemented Sprint 2 (D-079): `/public` landing + privacy notice; public-KB provisioning remains deployment work |
| CH-02 | LDA-AUTH-01 Reviewer role | Mandatory for operations separation | High | EXTEND | UserRole enum, authz, admin/reviewer routes and navigation | Implemented Sprint 1 (D-078): migration `e7b8c9d0a1f2`, `require_reviewer`, `/reviewer` portal |
| CH-03 | LDA-OPS-01 Reviewer dashboard | Mandatory | Medium | ADD | Reviewer review queue, content status, duplicate decisions, audit visibility | Implemented Sprint 1 (D-078): `/reviewer` overview/documents/duplicates/audit |
| CH-04 | FR-ADM-05 User CRUD | Mandatory | High | EXTEND | Admin API, users UI, migration only if role/grant fields change | Pending detailed authz matrix |
| CH-05 | FR-MDL-01 LLM management | Mandatory | High | ADD | LLM registry, encrypted/hashed secret handling, model assignment, revoke | Pending security decision |
| CH-06 | FR-CHT-06 / chat management | Mandatory | High | ADD | Transcript review, filtering, FAQ capture, approval workflow | Pending privacy and retention decisions |
| CH-07 | FR-ADM-04 document CRUD | Mandatory | High | EXTEND | Purge/replace beyond existing archive/restore, audited document lifecycle | Pending destructive-action policy |
| CH-08 | FR-SRC-01/02/03 Source management | Mandatory/optional | Medium | EXTEND | Website source registry, refresh scheduling, provenance, optional DB source | Needs source scope decision |
| CH-09 | FR-EMB-01 Public widget | Launch-dependent | High | ADD | Public embed route, CSP/origin policy, proxy/embed script, public KB | Pending hosting/domain decision |
| CH-10 | FR-CFG-01/02 Model/chunk/retrieval controls | Defer | High | ADD | Eval-gated versioned configuration and reindex | Out of initial portal release unless approved |
| CH-11 | FR-AGT-01/02 MCP and agents | Defer | High | ADD | MCP registry, agent schemes, sandbox, audit | Future package |

## Minimum-change order

1. Database/test/documentation corrections where they block safe implementation.
2. Reviewer role and route separation.
3. Public LDA portal shell and public KB/chat deployment.
4. Document review and full document lifecycle.
5. User management.
6. Chat review, filtering and FAQ management.
7. LLM management.
8. Embeddable widget only after public and security gates.
9. Agents and runtime model/chunk controls remain deferred.

