"""Unit coverage for joining capture sources with library document state."""

from __future__ import annotations

import json
import uuid
from hashlib import sha256
from pathlib import Path
from types import SimpleNamespace

from app.core.config import Settings
from app.db.enums import DocumentStatus
from app.services.web_captures import WebCaptureService


class _Result:
    def __init__(self, rows: list[object]) -> None:
        self._rows = rows

    def all(self) -> list[object]:
        return self._rows


class _FakeSession:
    """Route rows by the query shape: url match, hash match or local documents."""

    def __init__(
        self,
        *,
        by_url: list[object] | None = None,
        by_sha: list[object] | None = None,
        local: list[object] | None = None,
    ) -> None:
        self._by_url = by_url or []
        self._by_sha = by_sha or []
        self._local = local or []

    def scalars(self, statement: object) -> _Result:
        sql = str(statement)
        # The column list appears in every SELECT, so match WHERE-clause shapes.
        if "documents.sha256 IN" in sql:
            return _Result(self._by_sha)
        if "documents.source_url IS NULL" in sql:
            return _Result(self._local)
        return _Result(self._by_url)


def _settings(tmp_path: Path) -> Settings:
    return Settings(
        documents_dir=tmp_path / "data/documents",
        lda_documents_dir=tmp_path / "data/LDA_documents",
    )


def _write_manifest(tmp_path: Path, entries: list[dict[str, object]]) -> None:
    directory = tmp_path / "data/websites"
    directory.mkdir(parents=True)
    (directory / "manifest.json").write_text(
        json.dumps(
            {
                "base": "https://lda.gop.pk",
                "pages": [{"url": "https://lda.gop.pk/"}],
                "documents": entries,
            }
        ),
        encoding="utf-8",
    )


def test_summary_pairs_captures_with_documents_by_source_url(tmp_path: Path) -> None:
    _write_manifest(
        tmp_path,
        [
            {"filename": "NOC.pdf", "heading": "Forms", "status": 200, "url": "https://x/NOC.pdf"},
            {
                "filename": "Gone.pdf",
                "heading": "Forms",
                "status": 404,
                "url": "https://x/Gone.pdf",
            },
        ],
    )
    document = SimpleNamespace(
        id=uuid.uuid4(),
        source_url="https://x/NOC.pdf",
        status=DocumentStatus.INDEXED,
    )

    summary = WebCaptureService(_FakeSession(by_url=[document]), _settings(tmp_path)).summary()

    assert summary.available is True
    assert summary.page_count == 1
    assert [item.filename for item in summary.documents] == ["NOC.pdf", "Gone.pdf"]
    assert summary.documents[0].document_id == document.id
    assert summary.documents[0].document_status is DocumentStatus.INDEXED
    assert summary.documents[1].document_id is None
    assert summary.documents[1].document_status is None


def test_summary_lists_lda_documents_with_status_and_keeps_ingested_ones(
    tmp_path: Path,
) -> None:
    directory = tmp_path / "data/LDA_documents"
    directory.mkdir(parents=True)
    payload = b"%PDF-1.4 staged document"
    (directory / "staged.pdf").write_bytes(payload)
    digest = sha256(payload).hexdigest()
    matched = SimpleNamespace(
        id=uuid.uuid4(),
        source_url=None,
        sha256=digest,
        filename="staged.pdf",
        title="staged",
        status=DocumentStatus.INDEXED,
    )
    ingested = SimpleNamespace(
        id=uuid.uuid4(),
        source_url=None,
        sha256="f" * 64,
        filename="consumed.pdf",
        title="consumed",
        status=DocumentStatus.REVIEW_REQUIRED,
    )

    summary = WebCaptureService(
        _FakeSession(by_sha=[matched], local=[matched, ingested]), _settings(tmp_path)
    ).summary()

    assert summary.available is True
    by_name = {item.filename: item for item in summary.documents}
    assert by_name["staged.pdf"].document_id == matched.id
    assert by_name["staged.pdf"].document_status is DocumentStatus.INDEXED
    assert by_name["staged.pdf"].bytes == len(payload)
    assert by_name["consumed.pdf"].document_id == ingested.id
    assert by_name["consumed.pdf"].document_status is DocumentStatus.REVIEW_REQUIRED
    assert len(summary.documents) == 2


def test_summary_reports_missing_manifest(tmp_path: Path) -> None:
    summary = WebCaptureService(_FakeSession(), _settings(tmp_path)).summary()

    assert summary.available is False
    assert summary.documents == []
