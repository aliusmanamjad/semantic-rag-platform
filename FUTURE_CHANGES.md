# Future Changes — Organogram, Wing KBs, Cross-Wing Consultation & Config Info

> **Status:** OPEN DELIBERATION for the major platform changes (items 2–6); item 1 (read-only effective config page) was clarified and implemented separately on 2026-12-25 (D-083). No major platform change is approved or started.
> **Opened:** 2026-12-25
> **Snapshot commit:** `d1add9e` on `feat/public-chat-confidence` (includes KB click-through `ba6ac9e`); item 1 read-only config work is on top of this commit in the working tree.
> **How to use this file:** read it first next session, fill in the answers/decisions log at the bottom, then turn confirmed answers into PRD/ARCHITECTURE/DECISIONS entries before coding.

---

## 1. Request captured from deliberation

Major changes requested (items 2–6 remain deliberation only pending deep questions; item 1 clarified and implemented separately):

1. **Chunking/config page (clarified and implemented 2026-12-25):** only show the effective implemented chunking policy/style/algorithm and applied settings as read-only information, with no editable chunk size/overlap/top-K controls (see D-083). Implemented on `/admin/embedding-chunk-config` from actual `Settings`.
2. **KB hierarchy:** make a graph-like hierarchy of the KBs.
3. **Separate KBs per user/unit:** currently documents are embedded as a single source in the backend; the user wants to assign separate KB(s) to separate users.
4. **Organogram-based logins and roles:** the organisation's organogram is available on its website; infer roles and directorate-wise logins from it. Example given: LDA → wings (town planning, housing, engineering, law, finance, coordination and HR; note: "4 wings" was stated but six areas were listed — needs clarification). Each wing has its own set of documents relating to LDA matters.
5. **Legal precedent guidance:** Law needs legal cases and guidance on a current case using previous cases concerning LDA.
6. **Cross-wing consultation:** Housing may need to consult Law on a particular matter while also using housing regulations and SOPs to process a case.

The user also said the deliberation may be stored in a separate file for later use; this file serves that purpose.

---

## 2. Verified current-state understanding

Verified from the codebase on 2026-12-25 (not assumptions):

- **KBs are flat.** `KnowledgeBase` has `id`, `name`, `description`, `access_level` (`private` / `authenticated` / `public`) only. There is no parent, org unit, hierarchy or graph model. See `backend/src/app/db/models/catalog.py`, `backend/src/app/services/catalog.py`.
- **One KB per document.** `Document.kb_id` is non-null, and duplicate detection is scoped within the same KB (`dedupe_store.py`). A document cannot currently belong to two KBs without duplication/re-upload.
- **Shared vector store with SQL access filtering.** Chunks/embeddings live in one pgvector-backed store; retrieval filters allowed `kb_id`s in SQL (`vector_store.py`, `retrieval.py`). All KBs share the same embedding model/dimension from `Settings`.
- **Chat searches every KB visible to the principal.** `RagQueryRequest` has no KB selector; `ChatService` retrieves across `visible_kb_ids`. UI has no KB scope picker.
- **Per-user KB grants already exist.** `user_kb_access` (admin-managed via Users → Edit access) grants individual users specific KBs. Regular users see granted KBs plus all `public` KBs; `authenticated` is not an automatic all-user grant. Admin and reviewer (`STAFF_ROLES`) currently see **all** KBs. API clients are separately scoped to KB IDs.
- **Roles are global and limited:** `admin`, `reviewer`, `user`. Self-registration (`/api/v1/auth/register`) is open and creates a `user`. There are no org units, wing/directorate roles, delegated KB administrators, approvers or consultation roles.
- **No matter/case or consultation model.** No `case`, `matter`, legal-case metadata, consultation request, assignment or reply workflow exists.
- **Chunking is global and deterministic.** Recursive character splitting with configurable ordered separators (`CHUNK_SEPARATORS`), size (`CHUNK_SIZE_CHARS`) and overlap (`CHUNK_OVERLAP_CHARS`), supplied from environment-backed `Settings.chunk_config()`. The implemented strategy identifier is `recursive_character`.
- **Config display is now truthful and read-only (implemented 2026-12-25):** `/admin/embedding-chunk-config` shows effective `Settings` used by indexing/retrieval via `GET /api/v1/admin/config` (strategy, separator order, size/overlap, embedding model/dim, retrieval top-K/min score, keyword/rerank flags, LLM provider/model) with no editable controls. The ineffective `PATCH /api/v1/admin/config`, frontend mutation/form schema and override merge were removed. The legacy `config_overrides` table remains in the schema but is unused pending a migration decision (Q16, D-083).
- **Model assignment exists per role + optional KB.** `LlmAssignment` can bind an LLM model to a role and optionally one KB (`llm_registry.py`); this could support pinning sensitive KBs to approved/local models.
- **Public chat** is opt-in, public-KB-only, and can be pinned to specific public KB IDs via `PUBLIC_CHAT_KB_IDS`.
- **Prior answers display:** streamed answers show evidence level + confidence badge; persisted authenticated history still does not store evidence/confidence (separate known issue).

---

## 3. Design questions for the next session

Answer by question number; partial answers are fine. Questions marked **★** are the minimum needed to draft an architecture.

### A. Organogram and role model

- **Q1 ★ Authoritative organogram:** please share the exact URL(s) or paste the tree from the website. Which areas are actual wings vs directorates/attached cells (the request said "4 wings" but listed town planning, housing, engineering, law, finance, coordination & HR)? I need exact wing → directorate → section names, codes and reporting lines, and confirmation of whether the website organogram is current/complete (or whether I may derive it from `lda.gop.pk`).
- **Q2 Granularity and KB attachment:** should the hierarchy be LDA → Wing → Directorate → Section/Unit? At which level(s) do KBs attach? Can one node own several functional KBs (e.g. Housing Regulations, Housing SOPs, Housing Circulars)?
- **Q3 User membership:** does a user have one primary org unit, or can they belong to multiple? Should cross-wing access be an explicit additional grant rather than changing their home unit?
- **Q4 Delegated administration:** do you want wing/directorate KB managers (focal persons) who can upload/manage documents and users only within their own subtree, while global admin retains platform control? Or keep all management global-admin-only?
- **Q5 Roles and signup:** which roles beyond `admin` / `reviewer` / `user` are needed (e.g. wing admin, document approver, law officer/consultation responder)? Should staff self-registration be disabled in favour of admin provisioning or SSO/email-domain login? Should admin/reviewer continue to see every wing's KBs, or should need-to-know apply to them too?

### B. KB hierarchy and embedding separation

- **Q6 ★ What does "graph-like hierarchy of KBs" mean** — any or all of:
  - an **org tree** where units own KBs and access inherits down the tree;
  - a **KB taxonomy** (parent/child KBs) where querying a parent searches descendants, and a KB may have multiple parents;
  - a **knowledge graph** linking cases, regulations, sections and matters; or
  - primarily a **visual graph page** (admin/staff only?) vs a nested tree with expand/collapse and actions such as "open KB", "view documents", "manage access"?
  Please describe what a user should be able to do on the graph.
- **Q7 Inheritance and exceptions:** should child units/KBs inherit read access from the parent by default, with explicit cross-wing exceptions? Can a KB be shared with a specific wing/role without granting the entire subtree?
- **Q8 Chat query scope:** for a Housing user who also has consultation access to Law, should chat search: own-wing KBs by default, all permitted KBs, or a user-selected KB/node? Should there be a KB/scope selector in chat? Should answers identify the source wing/KB?
- **Q9 Shared documents:** can one document belong to multiple KBs (e.g. a common regulation needed by Housing and Law) without re-uploading/re-embedding? Currently the schema enforces one KB per document; this affects dedupe scope, citations and access checks.
- **Q10 ★ Logical vs physical separation:** when the request says "currently they are embedding as single source in the backend", is the requirement separate **physical** indexes per KB/wing, or is strict **logical** separation in the shared pgvector store sufficient? Should there be one global embedding model/dimension for all KBs, or per-wing embedding models? Physical or per-model separation would be a much larger migration; logical isolation already filters in SQL.

### C. Legal precedents, housing SOPs and cross-wing consultation

- **Q11 Legal corpus:** what exactly will Law load — judgments, orders, legal opinions, statutes, notifications? Which courts/forums, languages, scanned/Urdu PDFs? Is there an existing case register/CSV to import? What metadata is needed to search/filter (case number, court, year, parties, section, issue, outcome, concerned wing)?
- **Q12 ★ Legal guidance output:** will a law officer paste current facts/draft and expect analogous precedents with reasoning and case/page citations, a draft legal note for officer review, or conversational Q&A? Should the UI clearly mark output as research/draft requiring an authorised officer's sign-off?
- **Q13 ★ What is a "matter"** operationally: an existing case/file number, a subject, or a wing task? Do we need a `Matter`/`Case` entity grouping multiple documents and consultation threads, or is each judgment a standalone document and a consultation just a chat question? Is there an existing numbering/register convention to follow?
- **Q14 ★ Cross-wing consultation workflow** — which is the actual requirement:
  - **(a) Simple consultation access:** Housing users can query an approved Law KB (precedents/opinions) directly;
  - **(b) Formal consultation:** Housing raises a request against a matter (attaching draft/question/files), routes it to Law, a law officer is assigned, answers (possibly AI-drafted then reviewed/approved), with status/SLA/audit; or
  - **both**, with one as MVP?
- **Q15 Cross-wing boundaries:** should Housing read the whole Law KB or only selected collections? Should access be scoped per matter and/or time-boxed? May Law see the Housing matter's context and documents? Is consultation one-way (Housing → Law) or any wing → any wing? Who approves shares — global admin, wing admin, or the requested party?

### D. Read-only chunking/config info

- **Q16 Config page scope (scope answered 2026-12-25):** `/admin/embedding-chunk-config` is now purely informational, showing the effective implemented pipeline (recursive character splitting, separator order, chunk size/overlap, embedding model/dim, retrieval top-K/min score and keyword/rerank flags) from `Settings` with editing removed (D-083). **Open:** should the legacy, unused `config_overrides` table be removed by a future migration, or left in place for possible future admin-editing? The ineffective `PATCH /api/v1/admin/config` endpoint is already removed.
- **Q17 Which "filters"** do you mean — chunking filters (size, overlap, separators), retrieval filters (top-K, min score, keyword/rerank/query expansion), or ingestion/OCR filters? The current informational page shows separators plus retrieval top-K/min score/keyword/rerank; should it also show ingestion/OCR/query-expansion settings, and do you want the same read-only info shown when creating a KB or on each KB/node page?
- **Q18 Config scope:** should all wings/KBs share **one global pipeline config shown as info**, or should different wings/KBs have different chunking settings configured by deployment/admin and only displayed in the UI? (Per-KB chunking would require re-indexing and tracking chunk config per version.)

### E. Confidentiality, migration and rollout

- **Q19 ★ Privacy and model routing:** should Law cases/consultations and sensitive Housing documents be blocked from external LLM APIs and pinned to approved/local models per KB or wing? (The existing LLM registry can assign models by role + KB.) Who may read chat transcripts/audit trails — only the user, wing admin, global admin? Any retention or legal-privilege requirements?
- **Q20 Existing data migration:** what KBs/documents/users currently exist, and how should they map into the new tree? Should the public LDA KB remain public under a specific node? What happens to existing self-registered users with no wing assigned?
- **Q21 ★ Phasing and pilot:** suggested order (confirm or reorder):
  - **Phase 1:** org tree + wing KBs + subtree-scoped authorization + delegated wing admin (read-only effective config info already implemented 2026-12-25).
  - **Phase 2:** Housing/Law KBs, cross-wing access/consultation flow, legal case metadata and precedent UX.
  - **Phase 3:** formal matter workspace, graph visualization/relationships, advanced workflow/audit.
  Which wing is the pilot? Can you provide a small representative set of Law cases and Housing SOPs/regulations plus desired test questions to validate retrieval quality before building workflow?

---

## 4. Proposed working assumptions (unapproved — confirm or reject)

These are straw-man defaults to speed up deliberation; except for the confirmed global read-only config page in item 4, none are decisions yet:

1. Keep one global embedding model + shared pgvector storage, enforce logical KB isolation strictly in SQL; do not build per-wing physical indexes unless Q10 requires it.
2. Model the organogram as an explicit org-unit tree (LDA → Wing → Directorate → Section/Unit), with KBs attached to nodes and read access inherited downward plus explicit cross-wing grants.
3. Keep admin/reviewer global read scope for operations initially, but add wing-scoped admins/focal persons for day-to-day content; revisit if need-to-know applies to staff roles.
4. **Confirmed and implemented for the global admin page (2026-12-25):** `/admin/embedding-chunk-config` is read-only from effective environment `Settings`. Still unapproved: showing the same read-only info on KB/node views (Q17) and keeping chunking global vs per-KB configuration (Q18).
5. Start with simple cross-wing access (Housing queries an approved Law KB) before building a formal matter/consultation workflow, unless Q14 confirms the workflow is required for the pilot.
6. Pin confidential wings to approved/local LLM models through the existing registry if Q19 requires it.

---

## 5. Answers and decisions log (fill in next session)

| Date | Question(s) | Decision / Answer | Decided by | Notes / follow-up |
|---|---|---|---|---|
| 2026-12-25 | — | Deliberation opened; awaiting answers | — | See minimum questions: Q1, Q6, Q10, Q13–Q14, Q16 (legacy table disposition), Q19, Q21 |
| 2026-12-25 | Q16 (page scope) | `/admin/embedding-chunk-config` shows the effective implemented chunking policy/style/algorithm and applied pipeline settings read-only from `Settings`, with no editable chunk size/overlap/top-K controls. Implemented with effective `GET /api/v1/admin/config`; ineffective `PATCH /api/v1/admin/config` and override merge removed. Legacy `config_overrides` table retained unused pending a migration decision. | User clarification; implemented | D-083; API + frontend tests added; see Q16–Q18 for remaining config questions |
| | | | | |

### Items to collect

- [ ] Organogram URL or authoritative snapshot/tree; wing vs directorate naming resolved
- [ ] Confirmed role list and login/provisioning approach
- [ ] Definition of KB hierarchy/graph and inheritance/exception model
- [ ] Logical vs physical KB isolation decision; embedding model scope
- [ ] Legal corpus inventory and required metadata
- [ ] Definition of "matter"/case and chosen cross-wing consultation scope (a/b/both)
- [ ] Sensitive-data/model-routing and transcript-audit requirements
- [ ] Existing KB/user/document inventory and migration mapping
- [ ] Remaining config choices: Q16 legacy `config_overrides` table disposition, Q17 additional filters/KB-page display, Q18 global vs per-KB chunking
- [ ] Pilot wing, sample corpus, and evaluation questions

---

## 6. Next-session agenda

1. Fill the answers table (at minimum Q1, Q6, Q10, Q13–Q14, Q19, Q21; plus remaining config choices Q16 table disposition, Q17 filter scope/KB display, Q18 per-KB config). Item 1 read-only config display is already implemented (D-083).
2. Confirm/correct section 4 assumptions and select the pilot wing.
3. Convert confirmed answers into PRD requirement IDs, ARCHITECTURE updates and DECISIONS entries (plus a migration/authorization matrix).
4. Create a feature branch, write failing authz tests for the org/KB hierarchy first, then implement Phase 1 only after approval.
