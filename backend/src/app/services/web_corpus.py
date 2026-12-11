"""Acquire website sources into the local corpus (precursor of D-034's WebSource).

The crawler is browser-free: it follows same-host links, honours ``robots.txt``,
stores every page as an immutable HTML capture plus normalized text, and can
download document files both from anchors and from filename lists embedded in
Inertia ``data-page`` props (resolved against configured download base paths).
Everything is recorded in ``<output_dir>/manifest.json``.
"""

from __future__ import annotations

import json
import re
import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from hashlib import sha256
from html import unescape
from pathlib import Path
from typing import Any
from urllib.parse import quote, urljoin, urlparse
from urllib.robotparser import RobotFileParser

import httpx

DOCUMENT_EXTENSIONS = (".pdf", ".doc", ".docx", ".xls", ".xlsx", ".zip", ".csv")

_TAG = re.compile(r"(?s)<[^>]+>")
_HEAD = re.compile(r"(?is)<head[^>]*>.*?</head>")
_SCRIPT = re.compile(r"(?is)<(script|style)[^>]*>.*?</\1>")
_ANCHOR = re.compile(r'(?is)<a\b[^>]*\bhref="([^"]+)"[^>]*>(.*?)</a>')
_HEADING = re.compile(r"(?is)<h([1-6])[^>]*>(.*?)</h\1>")
_TITLE = re.compile(r"(?is)<title[^>]*>(.*?)</title>")
_INERTIA = re.compile(r'(?s)data-page="([^"]+)"')
_ASSET = re.compile(r"(?i)\.(pdf|docx?|xlsx?|zip|csv|jpe?g|png|gif|svg|webp|mp4|css|js)$")


@dataclass(frozen=True)
class CrawlConfig:
    """Limits for one acquisition run."""

    max_pages: int = 30
    delay_sec: float = 0.3
    timeout_sec: float = 60.0
    download_bases: tuple[str, ...] = ()
    extensions: tuple[str, ...] = DOCUMENT_EXTENSIONS


def clean_text(html: str) -> str:
    """Return readable text with scripts, styles and head metadata removed."""
    without_head = _HEAD.sub(" ", html)
    without_scripts = _SCRIPT.sub(" ", without_head)
    return re.sub(r"\s+", " ", unescape(_TAG.sub(" ", without_scripts))).strip()


def page_title(html: str) -> str | None:
    match = _TITLE.search(html)
    return clean_text(match.group(1)) if match else None


def page_headings(html: str) -> list[str]:
    headings: list[str] = []
    for match in _HEADING.finditer(html):
        text = clean_text(match.group(2))
        if text:
            headings.append(text)
    return headings


def anchor_links(html: str, base: str) -> list[tuple[str, str]]:
    """Resolve every anchor to an absolute URL with its visible text."""
    return [
        (urljoin(base, href), clean_text(text))
        for href, text in _ANCHOR.findall(html)
        if href and not href.startswith(("#", "mailto:", "javascript:", "tel:"))
    ]


def inertia_document_names(html: str, extensions: tuple[str, ...]) -> list[str]:
    """Find filename strings in Inertia page props (for JS-rendered file lists)."""
    payload = _inertia_payload(html)
    if payload is None:
        return []
    found: set[str] = set()

    def walk(node: object) -> None:
        if isinstance(node, list):
            for item in node:
                walk(item)
        elif isinstance(node, dict):
            for item in node.values():
                walk(item)
        elif isinstance(node, str) and node.lower().endswith(extensions):
            found.add(node)

    walk(payload)
    return sorted(found)


def slug_for(url: str) -> str:
    path = urlparse(url).path
    cleaned = re.sub(r"[^a-z0-9]+", "-", path.lower()).strip("-")
    return cleaned or "home"


def _inertia_payload(html: str) -> object | None:
    match = _INERTIA.search(html)
    if match is None:
        return None
    try:
        return json.loads(unescape(match.group(1)))
    except json.JSONDecodeError:
        return None


def inertia_text(html: str) -> str:
    """Collect prose-like strings from Inertia props for JS-rendered pages."""
    payload = _inertia_payload(html)
    if payload is None:
        return ""
    parts: list[str] = []

    def walk(node: object) -> None:
        if isinstance(node, list):
            for item in node:
                walk(item)
        elif isinstance(node, dict):
            for item in node.values():
                walk(item)
        elif isinstance(node, str):
            value = node.strip()
            if len(value) >= 24 and " " in value and not value.lower().startswith(("http", "/")):
                parts.append(value)

    walk(payload)
    return "\n".join(dict.fromkeys(parts))


def load_manifest(output_dir: Path) -> dict[str, Any] | None:
    path = output_dir / "manifest.json"
    if not path.is_file():
        return None
    try:
        # utf-8-sig tolerates a BOM left by editing tools; corrupt files are ignored.
        payload: dict[str, Any] = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None
    return payload


class WebCorpusCrawler:
    """Capture one site into the local corpus and write a manifest."""

    def __init__(self, client: httpx.Client, output_dir: Path, config: CrawlConfig) -> None:
        self._client = client
        self._output = output_dir
        self._config = config
        self._manifest: dict[str, Any] = {
            "base": None,
            "fetched_at": datetime.now(UTC).isoformat(),
            "pages": [],
            "documents": [],
        }
        self._seen_documents: set[str] = set()

    def crawl(self, url: str) -> dict[str, Any]:
        start = url if url.endswith("/") else f"{url}/"
        parsed = urlparse(start)
        self._manifest["base"] = f"{parsed.scheme}://{parsed.netloc}"
        robots = self._robots(start)
        queue = [start]
        seen: set[str] = set()
        while queue and len(self._manifest["pages"]) < self._config.max_pages:
            current = queue.pop(0)
            if current in seen or not robots.can_fetch("*", current):
                continue
            seen.add(current)
            self._capture_page(current, queue, seen)
            time.sleep(self._config.delay_sec)
        self._write_manifest()
        return self._manifest

    def _capture_page(self, url: str, queue: list[str], seen: set[str]) -> None:
        entry: dict[str, Any] = {
            "url": url,
            "status": None,
            "title": None,
            "headings": [],
            "slug": slug_for(url),
        }
        try:
            response = self._client.get(
                url, follow_redirects=True, timeout=self._config.timeout_sec
            )
            entry["status"] = response.status_code
            if response.status_code == 200 and "html" in response.headers.get("content-type", ""):
                html = response.text
                entry["title"] = page_title(html)
                entry["headings"] = page_headings(html)[:40]
                self._store_page(entry, html)
                self._collect_links(url, html, queue, seen)
        except httpx.HTTPError as exc:
            entry["error"] = f"{type(exc).__name__}: {exc}"
        self._manifest["pages"].append(entry)

    def _store_page(self, entry: dict[str, Any], html: str) -> None:
        slug = str(entry["slug"])
        directory = self._output / "originals" / slug
        directory.mkdir(parents=True, exist_ok=True)
        (directory / "index.html").write_text(html, encoding="utf-8")
        text = clean_text(html)
        if len(text) < 200:
            props = inertia_text(html)
            if props:
                text = f"{text}\n\n{props}".strip()
        normalized = self._output / "normalized" / f"{slug}.txt"
        normalized.parent.mkdir(parents=True, exist_ok=True)
        normalized.write_text(text, encoding="utf-8")
        entry["html"] = f"originals/{slug}/index.html"
        entry["text"] = f"normalized/{slug}.txt"
        entry["html_sha256"] = sha256(html.encode("utf-8")).hexdigest()
        entry["text_bytes"] = len(text.encode("utf-8"))

    def _collect_links(self, url: str, html: str, queue: list[str], seen: set[str]) -> None:
        host = urlparse(url).netloc
        headings = page_headings(html)
        heading = headings[0] if headings else (page_title(html) or "")
        for link, text in anchor_links(html, url):
            parsed = urlparse(link)
            if parsed.netloc != host:
                continue
            if parsed.path.lower().endswith(self._config.extensions):
                self._download(link, Path(parsed.path).name, heading or text)
            elif not _ASSET.search(parsed.path) and not parsed.query and link not in seen:
                queue.append(link)
        for name in inertia_document_names(html, self._config.extensions):
            for base in self._config.download_bases:
                candidate = urljoin(url, f"{base.rstrip('/')}/{quote(name)}")
                if self._download(candidate, name, heading, optional=True):
                    break

    def _download(self, url: str, filename: str, heading: str, *, optional: bool = False) -> bool:
        safe = Path(filename).name
        if not safe or url in self._seen_documents:
            return False
        entry: dict[str, Any] = {"filename": safe, "heading": heading, "url": url, "status": None}
        try:
            response = self._client.get(
                url, follow_redirects=True, timeout=self._config.timeout_sec
            )
            entry["status"] = response.status_code
            if response.status_code == 200:
                target = self._output / "downloads" / slug_for(url) / safe
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(response.content)
                self._seen_documents.add(url)
                entry.update(
                    {
                        "path": target.relative_to(self._output).as_posix(),
                        "bytes": len(response.content),
                        "sha256": sha256(response.content).hexdigest(),
                        "content_type": response.headers.get("content-type"),
                    }
                )
        except httpx.HTTPError as exc:
            entry["error"] = f"{type(exc).__name__}: {exc}"
        if entry["status"] == 200 or not optional:
            self._manifest["documents"].append(entry)
        return entry["status"] == 200

    def _robots(self, url: str) -> RobotFileParser:
        parser = RobotFileParser()
        robots_url = urljoin(url, "/robots.txt")
        parser.set_url(robots_url)
        try:
            response = self._client.get(robots_url, timeout=self._config.timeout_sec)
            if response.status_code == 200 and response.text.strip():
                parser.parse(response.text.splitlines())
            else:
                parser.parse([])
        except httpx.HTTPError:
            parser.parse([])
        return parser

    def _write_manifest(self) -> None:
        self._output.mkdir(parents=True, exist_ok=True)
        (self._output / "manifest.json").write_text(
            json.dumps(self._manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )


def new_run_id() -> str:
    """Stable identifier for a capture run (kept for future run records)."""
    return uuid.uuid4().hex


__all__ = [
    "CrawlConfig",
    "DOCUMENT_EXTENSIONS",
    "WebCorpusCrawler",
    "anchor_links",
    "clean_text",
    "inertia_document_names",
    "inertia_text",
    "load_manifest",
    "new_run_id",
    "page_headings",
    "page_title",
    "slug_for",
]
