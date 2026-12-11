# Local Source Inventory (memory)

v0.8 · 2026-12-09 · X1 rerun re-ingestion (live) · Status: **Accepted for local tracking**

## 1. Purpose

This file is the repo-local memory of source materials: immutable PDF originals and website captures. It is a human/agent record, **not** an API contract, a runtime cache, or a second source of truth. The database and the local file store remain authoritative; this inventory records what exists and what is only planned.

No website fetching/scraping was implemented in B0-B7 (D-034); the post-B7 crawler and ingestion now exist (D-072/D-073). Requested websites below are recorded with their actual state; nothing in this file claims that a source is usable for RAG unless its row is marked `INDEXED` and reconciles with the live DB; the 2026-12-08 X1 row is `DB_LOST`, while the 2026-12-09 re-ingestion row is `INDEXED` and reconciled in §3.2.

## 2. B0–B2 snapshot (before B3)

| Area | Result at 2026-11-28 |
|---|---|
| Phase 0 infrastructure | `docker compose config --quiet` passes; `postgres` and `redis` are `healthy` locally. Mermaid rendering remains unverified. |
| Backend B1/B2 checks | `uv lock --check`, `ruff`, `ruff format --check`, `mypy`, `alembic check` all pass; `pytest` 36/36 with real Postgres/Redis. |
| Runtime | `/health` 200, `/ready` 200 (DB, Redis, vector dimension and real Ollama), 21 OpenAPI paths, uniform error body and security headers verified. |
| Local DB | `knowledge_bases`, `users`, `api_clients`, `documents`, `document_versions`, `duplicate_candidates`, `duplicate_decisions` all have **0 rows**. |
| Local files | `data/documents/{inbox,processing,processed,rejected,failed}`, `data/extracted` and `data/ocr` contain only `.gitkeep`. No PDF originals, extracted text or OCR output exists. |
| Websites | `data/websites/` holds a captured public LDA corpus (30 pages + 39 files) and a SHA-256 manifest; admin ingestion into the document pipeline is implemented (D-072/D-073). |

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

**Current inventory: one real PDF on disk; the 2026-12-08 X1 DB row was lost in the truncation incident, and the 2026-12-09 re-ingestion row is live (`INDEXED`).**

| source_id | original filename | original path (relative to `data/`) | SHA-256 | bytes | KB | lifecycle state | active version | first seen (UTC) | notes |
|---|---|---|---|---:|---|---|---|---|---|
| 062ea58a-0c6a-4b6b-a7b7-c1517b68d8fd | lda-building-regulations-2019.pdf | documents/99/9901c6a9d5decf8b8e85d0570ab80787dd1e3dc3d15bd3f819e7389371797ffa.pdf | 9901c6a9d5decf8b8e85d0570ab80787dd1e3dc3d15bd3f819e7389371797ffa | 2094700 | LDA Building Regulations | DB_LOST | historical: c732aa1c-2efe-493e-a332-eb9f633317f5 | 2026-12-07T10:23:14Z | Digital 113-page LDA regulation PDF; original and 228 extracted artifacts remain on disk. X1 indexed it on 2026-12-07 (394 chunks = 394 embeddings); the DB rows were destroyed by a stray pytest truncate on 2026-12-08. Historical row kept for provenance. See §3.1. |
| c72a85e3-1a75-491e-9402-71546ad7fcc2 | lda-building-regulations-2019.pdf | documents/99/9901c6a9d5decf8b8e85d0570ab80787dd1e3dc3d15bd3f819e7389371797ffa.pdf | 9901c6a9d5decf8b8e85d0570ab80787dd1e3dc3d15bd3f819e7389371797ffa | 2094700 | Inbox | INDEXED | 8ffc4393-7750-40f2-891c-fd6e7a7faa05 | 2026-12-08T11:49:52Z | X1 rerun re-ingestion of the same immutable original; 113 pages, 394 chunks = 394 embeddings; reconciles with the DB and disk (§3.2). |

Recording rule: use `documents.id` as `source_id`; copy `document_versions.file_path`, `sha256` and byte size from the version row; use `knowledge_bases.name` for KB and `documents.status` for lifecycle state. Never record a `202` upload as processed or indexed.

### 3.1 X1 reconciliation (2026-12-08)

The following was reconciled immediately after the X1 run and was true at that time:

- `document_versions.file_path = 99/9901c6a9d5decf8b8e85d0570ab80787dd1e3dc3d15bd3f819e7389371797ffa.pdf`, resolved under the repo-root `data/documents/`; the file exists, is 2,094,700 bytes and its SHA-256 matches the recorded version hash.
- DB at execution: one document, one version (`v1`, `INDEXED`, 113 pages), `documents.active_version_id` set to that version, 394 `chunks`, 394 `chunk_embeddings`; no other version existed.
- Disk: `data/extracted/c732aa1c-2efe-493e-a332-eb9f633317f5/` contains 228 derived per-page/canonical/metadata artifacts; no `*.part` file remains in `data/documents/processing/`.
- Website capture W-002 now exists under `data/websites/`; W-001 remains `PLANNED_NOT_SCRAPED`.
- Known path hazard: `DOCUMENTS_DIR=./data/documents` and `EXTRACTED_DIR=./data/extracted` are relative, and `file_path` is relative. The X1 ingestion resolved them under the repo root; a process started from `backend/` would resolve the same setting to `backend/data/`. Pin absolute paths before another ingestion or deployment.

**DB loss (2026-12-08, 14:47 local / 09:47 UTC):** a stray `uv run pytest` ran without `POSTGRES_DB=rag_test`; the `api` fixture committed `TRUNCATE TABLE ... RESTART IDENTITY CASCADE` against the default `rag` database. The database now has no document, version, chunk, embedding, user, conversation, message or audit row. The on-disk original and extracted artifacts above were not touched. No dump, base backup, WAL archive or replication slot exists, so the rows are unrecoverable; this row is `DB_LOST`, not `INDEXED`. See `DEVELOPMENT_LOG.md` (2026-12-08 incident) and D-070.

### 3.2 X1 rerun reconciliation (2026-12-08/09)

- Re-ingested the same immutable original (SHA-256 verified) through `POST /api/v1/documents/inbox-scan` on the real API + Celery worker. Document `c72a85e3-1a75-491e-9402-71546ad7fcc2`, KB `Inbox` (`833cf380-7686-4f5a-85d7-fed10e4a1824`), version `8ffc4393-7750-40f2-891c-fd6e7a7faa05` (`v1`, `INDEXED`, 113 pages); `documents.active_version_id` points at it and no other version exists; 394 `chunks` = 394 `chunk_embeddings`.
- Processing jobs: VALIDATE 0.065 s, EXTRACT 5.152 s, NORMALIZE 2.125 s, DEDUPE 4.171 s, CHUNK 1.808 s, EMBED 123.428 s, INDEX 0.016 s; OCR PENDING (not required for a digital PDF).
- Disk: `data/extracted/8ffc4393-7750-40f2-891c-fd6e7a7faa05/` contains 228 artifacts; `data/documents/99/9901c6a9...pdf` exists with the recorded hash and 2,094,700 bytes; no `*.part` remains in `data/documents/processing/`.
- The historical `DB_LOST` row and the old `data/extracted/c732aa1c-.../` artifacts remain as history; they are not referenced by the live version.
- Path hazard still open: relative `DOCUMENTS_DIR`/`EXTRACTED_DIR` resolve against the repository root (`PROJECT_ROOT`), while a second copy of the PDF sits under `backend/data/documents/inbox/`. Pin absolute paths before deployment.

## 4. Website sources (scraped captures)

Captures are kept locally under `data/websites/originals/<slug>/index.html` with normalized text under `data/websites/normalized/<slug>.txt` and downloads under `data/websites/downloads/`; `data/websites/manifest.json` records URL, heading, bytes, status and SHA-256. `POST /api/v1/documents/web-ingest` registers pages and files as ordinary documents with `source_url` (D-073); originals stay in this capture tree.

| source_id | URL | classification | status | permission / policy | original capture | SHA-256 | last checked (UTC) | crawl scope | notes |
|---|---|---|---|---|---|---|---|---|---|
| W-001 | `http://172.16.130.200:91/dashboard` | internal | `PLANNED_NOT_SCRAPED` | `NOT_VERIFIED` | none | — | never | not agreed | Requires allow-list, credentials/authorization, robots/permission decision and rate limit before any fetch. |
| W-002 | `https://lda.gop.pk/` | public | `CAPTURED` | `ROBOTS_NO_RULES` | `data/websites/` (30 pages, 39 files) | see `data/websites/manifest.json` | 2026-12-10T14:35Z | 30-page cap, same-host, public pages | Captured with the permanent crawler (D-072); public pages and the 34 OWC forms, 3 authority-meeting PDFs and 2 tender/notice PDFs. Ingestion through `web-ingest` (D-073). |

Recording rule after implementation: store the original HTTP response body (HTML/PDF as received), content type, final URL, HTTP status, retrieval timestamp, robots/permission decision and SHA-256; then record the normalized text path. Never store cookies, auth headers or page content containing secrets in this file.

## 5. Reconciliation before each phase gate

1. Compare the DB counts with the rows above; a file without a version row or a version row without a file is a mismatch.
2. Verify every original with a SHA-256 check (`Get-FileHash <path> -Algorithm SHA256` on Windows, `sha256sum <path>` on Linux/macOS) and compare with `document_versions.content_sha256`.
3. Confirm no `*.part` file remains in `data/documents/processing/`.
4. Confirm every website row has a permission decision and an original capture before it can move out of `PLANNED_NOT_SCRAPED`.
5. Record mismatches in `DEVELOPMENT_LOG.md`; do not hide or weaken a failing check.

## 6. Related decisions

- D-034: website sources were proposed as a generic `WebSource` Protocol; **superseded for public LDA capture by D-072** (browser-free crawler) with D-073 (web-document ingestion). A multi-source registry, scheduling/refresh and external DB connectors remain unbuilt.
- D-035…D-037: B2 dependencies, auth/storage and non-terminal upload lifecycle.
- D-038: this local source inventory and the reserved website-capture layout.
- D-039…D-041: B3 dependencies, worker ports and first-upload retry fallback. B3 adds generated test PDFs and per-version extraction/OCR/normalization artifacts under `data/extracted/<version>/` and `data/ocr/<version>/`; these are derived files, not originals, and are intentionally absent from the originals table above. No real PDF has been ingested locally at the B3 gate.
- D-042…D-043: B4 duplicate detection and review. B4 reuses the B1 `document_versions.minhash` JSON column and writes the canonical-text fingerprint to `text_sha256`; it adds `duplicate_candidates` rows for exact, content and near matches inside the same KB. No new artifact directory is introduced and no real PDF has been ingested locally at the B4 gate. Test fixtures are generated under temporary paths by `tests/fixtures/generate.py`.
- D-044: B5 chunking writes `chunks` rows under a version and keeps normalized text in the existing `data/extracted/<version>/` tree; no new artifact directory, schema migration or real PDF ingestion. Chunks are derived values, not originals.
- D-045…D-047: B6 embeddings are derived vectors in the existing `chunk_embeddings` table with no new artifact directory or migration. Model weights are cached under `HF_HOME` when first used; changing the embedding model/dimension requires reprocess + re-embed of affected documents. No real PDF has been ingested locally at the B6 gate.
- D-048…D-051: B7 answer generation, chat persistence, public sessions and API keys add no source artifact directory and no schema migration. Versioned prompts live in `backend/src/rag/prompts/`; public transcripts stay process-local and public-session/API credentials are stored only as hashes. No real PDF has been ingested locally at the B7 gate; answer eval uses deterministic fake LLM streams.
