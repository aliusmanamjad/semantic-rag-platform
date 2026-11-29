# Local Source Inventory (memory)

v0.6 · 2026-11-29 · Post-B7 gate snapshot · Status: **Accepted for local tracking**

## 1. Purpose

This file is the repo-local memory of source materials: immutable PDF originals and website captures. It is a human/agent record, **not** an API contract, a runtime cache, or a second source of truth. The database and the local file store remain authoritative; this inventory records what exists and what is only planned.

No website fetching/scraping is implemented in B0–B7 (D-034). Requested websites below are recorded as `PLANNED_NOT_SCRAPED` and no network fetch has been performed. Nothing in this file claims that a source is indexed or usable for RAG.

## 2. B0–B2 snapshot (before B3)

| Area | Result at 2026-11-28 |
|---|---|
| Phase 0 infrastructure | `docker compose config --quiet` passes; `postgres` and `redis` are `healthy` locally. Mermaid rendering remains unverified. |
| Backend B1/B2 checks | `uv lock --check`, `ruff`, `ruff format --check`, `mypy`, `alembic check` all pass; `pytest` 36/36 with real Postgres/Redis. |
| Runtime | `/health` 200, `/ready` 200 (DB, Redis, vector dimension and real Ollama), 21 OpenAPI paths, uniform error body and security headers verified. |
| Local DB | `knowledge_bases`, `users`, `api_clients`, `documents`, `document_versions`, `duplicate_candidates`, `duplicate_decisions` all have **0 rows**. |
| Local files | `data/documents/{inbox,processing,processed,rejected,failed}`, `data/extracted` and `data/ocr` contain only `.gitkeep`. No PDF originals, extracted text or OCR output exists. |
| Websites | No scraped HTML, metadata or normalized text exists. |

## 3. PDF originals

B2 stores uploaded originals immutably through `LocalFileStore`. The canonical layout is:

```text
data/documents/inbox/                  manual/inbox imports (source copies, not originals)
data/documents/processing/*.part       temporary uploads; ignored and removed on failure
data/documents/<sha[:2]>/<sha>.pdf     immutable content-addressed original (authoritative)
data/documents/processed/              reserved for B3+ processing state
data/documents/rejected/               reserved for B3+ rejected state
data/documents/failed/                 reserved for B3+ failed state
data/extracted/                        extracted text (B3+)
data/ocr/                              OCR output (B3+)
```

`processed/`, `rejected/` and `failed/` are placeholders in B2; B2 does not move originals into them. Originals are never edited or overwritten. `INDEXED` and `documents.active_version_id` are set only by the B6 `INDEX` step after full chunk and embedding counts match; B6 vectors live in `chunk_embeddings` and need no new artifact directory. B7 adds chat/conversation rows, hashed public/API credentials and process-local public transcripts, but introduces no original, extracted-text, OCR or website artifact directory.

**Current inventory: no PDF originals recorded.**

| source_id | original filename | original path (relative to `data/`) | SHA-256 | bytes | KB | lifecycle state | active version | first seen (UTC) | notes |
|---|---|---|---|---:|---|---|---|---|---|
| — | — | — | — | — | — | — | — | — | No uploads/inbox documents exist in the local DB or on disk. |

Recording rule: use `documents.id` as `source_id`; copy `document_versions.file_path`, `content_sha256` and byte size from the version row; use `knowledge_bases.name` for KB and `documents.status` for lifecycle state. Never record a `202` upload as processed or indexed.

## 4. Website sources (scraped captures)

Planned captures will be kept locally under `data/websites/originals/<source_id>/<sha256>.<ext>` with extracted text under `data/websites/normalized/<source_id>/`. This path is **planned, not created**; adding it becomes active only in the post-B7 website-source package.

| source_id | URL | classification | status | permission / policy | original capture | SHA-256 | last checked (UTC) | crawl scope | notes |
|---|---|---|---|---|---|---|---|---|---|
| W-001 | `http://172.16.130.200:91/dashboard` | internal | `PLANNED_NOT_SCRAPED` | `NOT_VERIFIED` | none | — | never | not agreed | Requires allow-list, credentials/authorization, robots/permission decision and rate limit before any fetch. |
| W-002 | `https://lda.gop.pk/` | public | `PLANNED_NOT_SCRAPED` | `NOT_VERIFIED` | none | — | never | not agreed | Requires robots/terms check, allowed paths, crawl depth and refresh schedule before any fetch. |

Recording rule after implementation: store the original HTTP response body (HTML/PDF as received), content type, final URL, HTTP status, retrieval timestamp, robots/permission decision and SHA-256; then record the normalized text path. Never store cookies, auth headers or page content containing secrets in this file.

## 5. Reconciliation before each phase gate

1. Compare the DB counts with the rows above; a file without a version row or a version row without a file is a mismatch.
2. Verify every original with a SHA-256 check (`Get-FileHash <path> -Algorithm SHA256` on Windows, `sha256sum <path>` on Linux/macOS) and compare with `document_versions.content_sha256`.
3. Confirm no `*.part` file remains in `data/documents/processing/`.
4. Confirm every website row has a permission decision and an original capture before it can move out of `PLANNED_NOT_SCRAPED`.
5. Record mismatches in `DEVELOPMENT_LOG.md`; do not hide or weaken a failing check.

## 6. Related decisions

- D-034: website sources are a post-B6 work package behind a swappable `WebSource` Protocol.
- D-035…D-037: B2 dependencies, auth/storage and non-terminal upload lifecycle.
- D-038: this local source inventory and the reserved website-capture layout.
- D-039…D-041: B3 dependencies, worker ports and first-upload retry fallback. B3 adds generated test PDFs and per-version extraction/OCR/normalization artifacts under `data/extracted/<version>/` and `data/ocr/<version>/`; these are derived files, not originals, and are intentionally absent from the originals table above. No real PDF has been ingested locally at the B3 gate.
- D-042…D-043: B4 duplicate detection and review. B4 reuses the B1 `document_versions.minhash` JSON column and writes the canonical-text fingerprint to `text_sha256`; it adds `duplicate_candidates` rows for exact, content and near matches inside the same KB. No new artifact directory is introduced and no real PDF has been ingested locally at the B4 gate. Test fixtures are generated under temporary paths by `tests/fixtures/generate.py`.
- D-044: B5 chunking writes `chunks` rows under a version and keeps normalized text in the existing `data/extracted/<version>/` tree; no new artifact directory, schema migration or real PDF ingestion. Chunks are derived values, not originals.
- D-045…D-047: B6 embeddings are derived vectors in the existing `chunk_embeddings` table with no new artifact directory or migration. Model weights are cached under `HF_HOME` when first used; changing the embedding model/dimension requires reprocess + re-embed of affected documents. No real PDF has been ingested locally at the B6 gate.
- D-048…D-051: B7 answer generation, chat persistence, public sessions and API keys add no source artifact directory and no schema migration. Versioned prompts live in `backend/src/rag/prompts/`; public transcripts stay process-local and public-session/API credentials are stored only as hashes. No real PDF has been ingested locally at the B7 gate; answer eval uses deterministic fake LLM streams.
