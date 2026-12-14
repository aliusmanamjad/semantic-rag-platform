# Regression Matrix

| Behavior | Existing test/evidence | Required verification |
|---|---|---|
| PDF reaches INDEXED after count match | Unit/integration indexing tests; X1 rerun | Re-run ingestion and X1 evidence |
| OCR only applies to flagged pages | B3 mixed-PDF integration | Existing mixed-PDF tests |
| Duplicate review cannot overwrite originals | B4 unit/integration tests | Full duplicate suite |
| Active INDEXED versions only are retrieved | B6 retrieval tests | Retrieval integration and real eval |
| No evidence makes no LLM call | B7 answer eval and X1 rerun | Real answer eval + Ollama request log |
| Citation set is retrieved subset | B7 citation tests | Answer API/eval suite |
| Owner conversation isolation | B7 API tests; live Playwright | Anonymous/other-user 404 matrix |
| Public chat uses public KBs only | B7 public tests and live Playwright | Public isolation and public-KB matrix |
| Public portal stays public-only and accessible | `public-portal.test.tsx`; Playwright `public-portal.spec.ts` | Re-run 375/1280 axe and no staff links |
| Refresh token rotation/reuse | D-036 tests and live Playwright | API and browser 401 retry |
| Origin/proxy security | D-067 tests | Trusted/untrusted proxy matrix |
| Admin routes return 401/403 | API authz tests | Full reviewer/admin role matrix |
| Reviewer role uses only approved operations | `test_reviewer.py`; Playwright `reviewer.spec.ts`; `role-guard.test.tsx` | Re-run anon/user/reviewer/admin matrix and reviewer axe checks |
| Web capture and ingest remain idempotent | Web unit/API tests | Replay and SHA dedupe |
| Archive/restore preserves data | E1 migration/API/UI tests | Full migration and retrieval suite |
| Premium UI responsive behavior | Vitest and live screenshot/axe checks | Re-run 390/1440 axe and overflow |
| Database destructive tests stay guarded | D-070 unit/API guard | Run with and without `rag_test` |

