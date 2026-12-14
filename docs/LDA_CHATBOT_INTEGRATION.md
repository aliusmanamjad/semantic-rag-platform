# LDA chatbot integration

v0.3 · 2026-12-14 · Status: **Corpus captured and ingestion implemented (D-072/D-073); hosted portal implemented (D-079); embeddable widget and public-KB provisioning remain open.**

## 1. What the live site is

`https://www.lda.gov.pk` does not resolve. The live site is **`https://lda.gop.pk`** (Laravel + Inertia + Vite). Captured structure:

- Header: LDA blue logo, About Us, One Window App Status, Ballot Result, Quick Links (RTI, Authority Meetings, NAB Publications, Master plan, Public Notices, Downloads, Ballot Results, Eligible Applicants), Contact Us.
- Home: welcome hero, public notices, One Window application status, Resource Center (Lahore Master Plan, Tenders & Advertisement, Publications & Reports, Laws/Rules/Policies, FAQ, Downloads), Quick Services (Approved / Illegal / Regular Schemes, Building Plan Approval via eBiz Punjab), and the eBiz Punjab gateway.
- Downloads page: "One Window Application Forms" (34 PDF forms served from `/downloads/owc-form/<filename>`) and a "Documents" section.
- The chatbot should answer from: this website content, the 34 OWC forms, the Building and Zoning Regulations 2019, and the LDA PDFs.

## 2. Corpus acquisition (done 2026-12-10)

Stored under `data/websites/` (gitignored), recorded in `data/websites/manifest.json`:

- 30 rendered site pages: original HTML in `originals/<slug>/index.html`, readable text in `normalized/<slug>.txt`, with title and heading list per page.
- 39 documents in `downloads/`: the 34 OWC forms (`downloads/owc-forms/`), three authority-meeting PDFs and two tender/notice PDFs, each with URL, heading, bytes and SHA-256.
- `robots.txt` returned no rules. The crawl is capped at 30 pages; deeper sections can be captured later by raising the cap.
- Ingestion is implemented: an admin calls `POST /api/v1/documents/web-ingest` (or **Add corpus to library** in the documents section). Every captured page becomes its own `.txt` document and every PDF its own document, each carrying `source_url` and running the normal pipeline to `INDEXED`. Near-duplicate content stops at `REVIEW_REQUIRED` instead of being silently overwritten (D-043/D-073).

## 3. Three ways to put the assistant on the LDA site

### Way 1 - Embeddable widget via iframe (recommended)
The LDA site includes one script tag:

```html
<script src="https://assistant.example/embed.js" data-site="lda" defer></script>
```

`embed.js` injects a floating "Ask LDA" launcher and an `<iframe src="https://assistant.example/embed/chat">`. The iframe is same-origin with the RAG app, so the existing public-session cookie (`pubsid`) and the `/api/v1/public/chat` API work without CORS or exposing keys. The parent page only exchanges `postMessage` events (open/close, height, locale). Styling is isolated from the LDA theme, and `embed/chat` can carry LDA branding (blue header, white card, LDA logo) while remaining responsive.

Needs: an `embed/chat` route in this frontend, `embed.js`, `PUBLIC_CHAT_ENABLED=true`, a public knowledge base containing the LDA corpus, and the public rate limit.

### Way 2 - Native component calling the API (tightest visual fit)
Add a chat panel inside the LDA site itself (Bootstrap/Inertia), calling the RAG API through a **server-side proxy** on the LDA backend:

1. `POST /api/v1/public/sessions` -> `pubsid` cookie.
2. `POST /api/v1/public/chat` with SSE.

The proxy keeps credentials off the client, can enforce LDA-specific rate limits, and lets the UI match the site exactly. Needs CORS allow-listing if the browser calls the API directly (not recommended), or the proxy route if it does not. More work than Way 1, best appearance.

### Way 3 - Hosted assistant page (fastest, lowest risk)
Add an "Ask LDA Assistant" link (header or One Window section) to a hosted page `https://assistant.example/public/chat?kb=lda`, themed like LDA, optionally prefilled from the page the user came from. No embedding, no CORS, no script on the LDA site; the user leaves the site. Good pilot before Way 1.

**Implemented (2026-12-14):** the hosted portal is `/public` (landing) with `/public/privacy` and the config-gated `/public/chat` (D-079). Set `NEXT_PUBLIC_PUBLIC_CHAT_ENABLED=true`, create a **public** knowledge base, ingest the captured corpus with `POST /api/v1/documents/web-ingest`, and link `https://<assistant-host>/public` from the LDA site. The `?kb=` prefill is not implemented; retrieval scope stays implicit in the backend (D-029).

## 4. Prerequisites before any of the three

- **Website-source ingestion** (D-072/D-073): implemented - the crawler captures pages/downloads and `web-ingest` queues them as separate documents.
- **Public KB with the LDA corpus** and a grounded-answer eval on LDA questions.
- **Security review:** public rate limits, no secrets in the widget, privacy notice, and the existing no-evidence behaviour (no LLM call when nothing clears the threshold).
- **Ownership/hosting decision** for the assistant domain and TLS.
