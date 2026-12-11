"""Unit coverage for the permanent website-corpus crawler (no network)."""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

import httpx

from app.services.web_corpus import (
    CrawlConfig,
    WebCorpusCrawler,
    anchor_links,
    clean_text,
    inertia_document_names,
    inertia_text,
    load_manifest,
    page_headings,
    page_title,
    slug_for,
)


def test_clean_text_strips_scripts_styles_and_tags() -> None:
    html = "<style>.x{}</style><h1>Hello &amp; welcome</h1><script>alert(1)</script><p>Body</p>"
    assert clean_text(html) == "Hello & welcome Body"


def test_page_metadata() -> None:
    html = "<title>Docs - LDA</title><h1>Downloads</h1><h2>Forms</h2>"
    assert page_title(html) == "Docs - LDA"
    assert page_headings(html) == ["Downloads", "Forms"]


def test_anchor_links_resolve_and_skip_non_http_targets() -> None:
    html = '<a href="/about-us">About</a><a href="#top">Top</a><a href="mailto:x@y.z">Mail</a>'
    assert anchor_links(html, "https://lda.gop.pk/downloads") == [
        ("https://lda.gop.pk/about-us", "About")
    ]


def test_inertia_document_names_reads_escaped_props() -> None:
    payload = {
        "component": "Downloads",
        "props": {"owcForms": ["A.pdf", "B.pdf"], "other": "not-a-file"},
    }
    html = f'<div id="app" data-page="{escape(json.dumps(payload))}"></div>'
    assert inertia_document_names(html, (".pdf",)) == ["A.pdf", "B.pdf"]


def test_inertia_document_names_tolerates_missing_or_invalid_payload() -> None:
    assert inertia_document_names("<html></html>", (".pdf",)) == []
    assert inertia_document_names('<div data-page="not json"></div>', (".pdf",)) == []


def test_inertia_text_collects_prose_only() -> None:
    payload = {
        "props": {
            "content": "Lahore Development Authority welcomes you",
            "url": "https://lda.gop.pk/about-us",
            "short": "ok",
            "list": ["Another long enough prose value here"],
        }
    }
    html = f'<div data-page="{escape(json.dumps(payload))}"></div>'
    text = inertia_text(html)
    assert "Lahore Development Authority welcomes you" in text
    assert "Another long enough prose value here" in text
    assert "https://lda.gop.pk/about-us" not in text
    assert "ok" not in text.split()


def test_slug_for_paths() -> None:
    assert slug_for("https://lda.gop.pk/") == "home"
    assert (
        slug_for("https://lda.gop.pk/resource-center/lahore-master-plan")
        == "resource-center-lahore-master-plan"
    )


def test_crawler_captures_pages_and_documents(tmp_path: Path) -> None:
    pages = {
        "https://example.test/": (
            "<title>Home</title><h1>Home</h1>"
            '<a href="/about">About</a><a href="/files/a.pdf">Form A</a>'
        ),
        "https://example.test/about": (
            "<html><head><title>About</title></head><body><h1>About</h1></body></html>"
        ),
        "https://example.test/files/a.pdf": "PDF-BYTES",
        "https://example.test/robots.txt": "",
    }

    def handler(request: httpx.Request) -> httpx.Response:
        body = pages.get(str(request.url))
        if body is None:
            return httpx.Response(404)
        content_type = (
            "application/pdf" if str(request.url).endswith(".pdf") else "text/html; charset=utf-8"
        )
        return httpx.Response(200, text=body, headers={"content-type": content_type})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    manifest = WebCorpusCrawler(client, tmp_path, CrawlConfig(max_pages=5, delay_sec=0)).crawl(
        "https://example.test/"
    )

    assert [page["url"] for page in manifest["pages"]] == [
        "https://example.test/",
        "https://example.test/about",
    ]
    assert all(page["status"] == 200 for page in manifest["pages"])
    document = manifest["documents"][0]
    assert document["filename"] == "a.pdf"
    assert document["status"] == 200
    assert document["heading"] == "Home"
    assert (tmp_path / document["path"]).read_bytes() == b"PDF-BYTES"
    assert (tmp_path / "originals" / "home" / "index.html").is_file()
    assert (tmp_path / "normalized" / "about.txt").read_text(encoding="utf-8") == "About"
    assert json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))["base"] == (
        "https://example.test"
    )


def test_load_manifest_tolerates_bom_and_ignores_corrupt_files(tmp_path: Path) -> None:
    (tmp_path / "manifest.json").write_text(
        '{"base": "https://lda.gop.pk", "pages": [], "documents": []}',
        encoding="utf-8-sig",
    )
    manifest = load_manifest(tmp_path)
    assert manifest is not None
    assert manifest["base"] == "https://lda.gop.pk"

    (tmp_path / "manifest.json").write_bytes(b"\xff\xfe\x00not json")
    assert load_manifest(tmp_path) is None
    assert load_manifest(tmp_path / "missing") is None
