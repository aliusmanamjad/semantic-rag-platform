"""Reproducible B5 chunking eval set recorded in DEVELOPMENT_LOG.md."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

import pytest

from rag.domain.chunking import ChunkConfig, ChunkSource
from rag.services import chunk_version

pytestmark = pytest.mark.eval

_CASES = Path(__file__).with_name("chunking_cases.json")
_VERSION_ID = uuid.UUID("aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee")


def test_chunking_eval_set() -> None:
    payload = json.loads(_CASES.read_text(encoding="utf-8"))
    raw_config = payload["config"]
    config = ChunkConfig(
        size=raw_config["size"],
        overlap=raw_config["overlap"],
        separators=tuple(raw_config["separators"]),
    )
    for case in payload["cases"]:
        pages = tuple(
            ChunkSource(page_no=item["page_no"], text=item["text"]) for item in case["pages"]
        )
        chunks = chunk_version(version_id=_VERSION_ID, pages=pages, config=config)
        text = " ".join(chunk.text for chunk in chunks)

        assert len(chunks) >= case["min_chunks"], case["id"]
        assert [chunk.seq for chunk in chunks] == list(range(len(chunks))), case["id"]
        assert all(0 < len(chunk.text) <= config.size for chunk in chunks), case["id"]
        assert {chunk.page_start for chunk in chunks} <= set(case["expected_pages"]), case["id"]
        assert {chunk.page_end for chunk in chunks} <= set(case["expected_pages"]), case["id"]
        assert all(marker in text for marker in case["markers"]), case["id"]
