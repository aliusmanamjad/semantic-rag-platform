from __future__ import annotations

import json
import os
import time
import uuid
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.enums import DocumentStatus, JobStatus, JobStep, KBAccessLevel, PageClass
from app.db.models.audit import AuditLog
from app.db.models.auth import User, UserKbAccess
from app.db.models.catalog import (
    Document,
    DocumentVersion,
    KnowledgeBase,
    PageExtraction,
    ProcessingJob,
)
from app.db.models.rag import Chunk

PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n"


def _kb(app: FastAPI, name: str, level: KBAccessLevel = KBAccessLevel.PRIVATE) -> uuid.UUID:
    with app.state.session_factory() as session:
        record = KnowledgeBase(name=name, access_level=level)
        session.add(record)
        session.commit()
        session.refresh(record)
        return record.id


def _upload(client: TestClient, kb_id: uuid.UUID, name: str = "guide.pdf") -> dict[str, object]:
    response = client.post(
        "/api/v1/documents",
        files={"file": (name, PDF_BYTES, "application/pdf")},
        data={"kb_id": str(kb_id)},
    )
    assert response.status_code == 202, response.text
    return response.json()


def test_upload_requires_admin_and_valid_pdf(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    regular_user: User,
    sign_in,
) -> None:
    app, client = api
    kb_id = _kb(app, "Uploads")
    assert client.post("/api/v1/documents").status_code == 401

    sign_in(regular_user.email)
    denied = client.post(
        "/api/v1/documents",
        files={"file": ("guide.pdf", PDF_BYTES, "application/pdf")},
        data={"kb_id": str(kb_id)},
    )
    assert denied.status_code == 403

    sign_in(admin_user.email)
    bad = client.post(
        "/api/v1/documents",
        files={"file": ("guide.pdf", b"not a pdf", "application/pdf")},
        data={"kb_id": str(kb_id)},
    )
    assert bad.status_code == 400

    created = _upload(client, kb_id)
    assert created["status"] == "DISCOVERED"
    assert created["filename"] == "guide.pdf"
    assert isinstance(created["sha256"], str) and len(created["sha256"]) == 64

    with app.state.session_factory() as session:
        document = session.get(Document, uuid.UUID(str(created["id"])))
        assert document is not None
        versions = session.scalars(
            select(DocumentVersion).where(DocumentVersion.document_id == document.id)
        ).all()
        jobs = session.scalars(
            select(ProcessingJob).where(ProcessingJob.version_id == versions[0].id)
        ).all()
        assert len(versions) == 1
        assert [job.step for job in jobs] == [step for step in JobStep]
        assert all(job.status == JobStatus.PENDING for job in jobs)


def test_document_visibility_and_detail_shape(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    regular_user: User,
    sign_in,
) -> None:
    app, client = api
    private_id = _kb(app, "Private docs", KBAccessLevel.PRIVATE)
    shared_id = _kb(app, "Shared docs", KBAccessLevel.AUTHENTICATED)
    sign_in(admin_user.email)
    private_doc = _upload(client, private_id, "private.pdf")
    shared_doc = _upload(client, shared_id, "shared.pdf")
    doc_id = uuid.UUID(str(shared_doc["id"]))

    with app.state.session_factory() as session:
        version = session.scalar(
            select(DocumentVersion).where(DocumentVersion.document_id == doc_id)
        )
        assert version is not None
        session.add(
            PageExtraction(
                version_id=version.id,
                page_no=1,
                page_class=PageClass.NATIVE,
                method="PYMUPDF",
                char_count=12,
            )
        )
        session.commit()

    sign_in(regular_user.email)
    before = client.get("/api/v1/documents")
    assert before.status_code == 200
    assert str(shared_doc["id"]) not in {item["id"] for item in before.json()["items"]}

    sign_in(admin_user.email)
    with app.state.session_factory() as session:
        session.add(
            UserKbAccess(user_id=regular_user.id, kb_id=shared_id, granted_by=admin_user.id)
        )
        session.commit()

    sign_in(regular_user.email)
    listed = client.get("/api/v1/documents")
    assert listed.status_code == 200
    ids = {item["id"] for item in listed.json()["items"]}
    assert str(shared_doc["id"]) in ids
    assert str(private_doc["id"]) not in ids
    assert client.get(f"/api/v1/documents/{private_doc['id']}").status_code == 404

    detail = client.get(f"/api/v1/documents/{doc_id}")
    assert detail.status_code == 200
    assert detail.json()["page_extractions"][0]["class"] == "NATIVE"


def test_reprocess_creates_new_version(
    api: tuple[FastAPI, TestClient], admin_user: User, sign_in
) -> None:
    app, client = api
    kb_id = _kb(app, "Reprocess")
    sign_in(admin_user.email)
    created = _upload(client, kb_id)
    doc_id = str(created["id"])
    response = client.post(f"/api/v1/documents/{doc_id}/reprocess")
    assert response.status_code == 202
    versions = client.get(f"/api/v1/documents/{doc_id}/versions")
    assert [item["version_no"] for item in versions.json()] == [1, 2]


def test_retry_requires_failed_step(
    api: tuple[FastAPI, TestClient], admin_user: User, sign_in
) -> None:
    app, client = api
    kb_id = _kb(app, "Retry")
    sign_in(admin_user.email)
    created = _upload(client, kb_id)
    doc_id = uuid.UUID(str(created["id"]))
    response = client.post(f"/api/v1/documents/{doc_id}/retry")
    assert response.status_code == 409

    with app.state.session_factory() as session:
        document = session.get(Document, doc_id)
        version = session.scalar(
            select(DocumentVersion).where(DocumentVersion.document_id == doc_id)
        )
        assert document is not None and version is not None
        document.status = DocumentStatus.FAILED
        document.active_version_id = version.id
        version.status = DocumentStatus.FAILED
        job = session.scalar(select(ProcessingJob).where(ProcessingJob.version_id == version.id))
        assert job is not None
        job.status = JobStatus.FAILED
        session.commit()

    retried = client.post(f"/api/v1/documents/{doc_id}/retry")
    assert retried.status_code == 202
    assert retried.json()["status"] == "VALIDATING"
    jobs = client.get(f"/api/v1/documents/{doc_id}/jobs").json()
    assert len(jobs) == 9
    assert max(job["attempt"] for job in jobs) == 2


def test_archive_is_admin_only_hides_document_and_writes_audit(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    regular_user: User,
    sign_in,
) -> None:
    app, client = api
    kb_id = _kb(app, "Archive")
    sign_in(admin_user.email)
    created = _upload(client, kb_id)
    doc_id = str(created["id"])

    client.cookies.clear()
    assert client.delete(f"/api/v1/documents/{doc_id}").status_code == 401
    sign_in(regular_user.email)
    assert client.delete(f"/api/v1/documents/{doc_id}").status_code == 403
    assert client.post(f"/api/v1/documents/{doc_id}/restore").status_code == 403

    sign_in(admin_user.email)
    archived = client.delete(f"/api/v1/documents/{doc_id}")
    assert archived.status_code == 200, archived.text
    body = archived.json()
    assert body["archived_at"] is not None
    assert body["archived_by"] == str(admin_user.id)
    assert body["status"] == created["status"]

    listed = client.get("/api/v1/documents").json()["items"]
    assert doc_id not in {item["id"] for item in listed}
    included = client.get("/api/v1/documents", params={"include_archived": "true"}).json()
    assert doc_id in {item["id"] for item in included["items"]}
    assert client.get(f"/api/v1/documents/{doc_id}").status_code == 200
    assert client.post(f"/api/v1/documents/{doc_id}/reprocess").status_code == 409
    assert client.delete(f"/api/v1/documents/{doc_id}").status_code == 409

    sign_in(regular_user.email)
    assert client.get(f"/api/v1/documents/{doc_id}").status_code == 404
    assert client.get("/api/v1/documents", params={"include_archived": "true"}).status_code == 403

    with app.state.session_factory() as session:
        event = session.scalar(
            select(AuditLog).where(
                AuditLog.action == "DOCUMENT_ARCHIVED",
                AuditLog.target_id == uuid.UUID(doc_id),
            )
        )
        assert event is not None
        assert event.actor_user_id == admin_user.id
        versions = session.scalars(
            select(DocumentVersion).where(DocumentVersion.document_id == uuid.UUID(doc_id))
        ).all()
        assert len(versions) == 1


def test_restore_clears_archive_marker_and_writes_audit(
    api: tuple[FastAPI, TestClient], admin_user: User, sign_in
) -> None:
    app, client = api
    kb_id = _kb(app, "Restore")
    sign_in(admin_user.email)
    created = _upload(client, kb_id)
    doc_id = str(created["id"])
    assert client.delete(f"/api/v1/documents/{doc_id}").status_code == 200
    assert client.post(f"/api/v1/documents/{doc_id}/retry").status_code == 409

    restored = client.post(f"/api/v1/documents/{doc_id}/restore")
    assert restored.status_code == 200, restored.text
    assert restored.json()["archived_at"] is None
    assert restored.json()["archived_by"] is None
    assert restored.json()["status"] == created["status"]
    assert client.post(f"/api/v1/documents/{doc_id}/restore").status_code == 409
    listed = client.get("/api/v1/documents").json()["items"]
    assert doc_id in {item["id"] for item in listed}

    with app.state.session_factory() as session:
        event = session.scalar(
            select(AuditLog).where(
                AuditLog.action == "DOCUMENT_RESTORED",
                AuditLog.target_id == uuid.UUID(doc_id),
            )
        )
        assert event is not None
        assert event.actor_user_id == admin_user.id


def test_inbox_scan_only_enqueues_stable_pdfs(
    api: tuple[FastAPI, TestClient], admin_user: User, sign_in, test_settings
) -> None:
    app, client = api
    _kb(app, test_settings.inbox_default_kb_name)
    test_settings.inbox_dir.mkdir(parents=True, exist_ok=True)
    old = test_settings.inbox_dir / "old.pdf"
    old.write_bytes(PDF_BYTES)
    young = test_settings.inbox_dir / "young.pdf"
    young.write_bytes(PDF_BYTES)
    partial = test_settings.inbox_dir / "copy.part"
    partial.write_bytes(PDF_BYTES)
    broken = test_settings.inbox_dir / "broken.pdf"
    broken.write_bytes(b"<html>not a pdf</html>")
    stale = time.time() - test_settings.inbox_min_file_age_sec - 5
    os.utime(old, (stale, stale))
    os.utime(broken, (stale, stale))

    sign_in(admin_user.email)
    scan = client.post("/api/v1/documents/inbox-scan")
    assert scan.status_code == 202
    assert scan.json() == {"enqueued": 1, "rejected": 1}
    assert not old.exists() and not broken.exists()
    assert young.exists() and partial.exists()
    assert list(Path(test_settings.documents_dir).glob("*/*.pdf"))
    quarantined = list(test_settings.rejected_dir.glob("*broken.pdf"))
    assert len(quarantined) == 1
    assert quarantined[0].read_bytes() == b"<html>not a pdf</html>"


def test_inbox_scan_targets_the_requested_knowledge_base(
    api: tuple[FastAPI, TestClient], admin_user: User, sign_in, test_settings
) -> None:
    app, client = api
    target = _kb(app, "Scan target")
    test_settings.inbox_dir.mkdir(parents=True, exist_ok=True)
    source = test_settings.inbox_dir / "targeted.pdf"
    source.write_bytes(PDF_BYTES)
    stale = time.time() - test_settings.inbox_min_file_age_sec - 5
    os.utime(source, (stale, stale))

    sign_in(admin_user.email)
    scan = client.post(f"/api/v1/documents/inbox-scan?kb_id={target}")
    assert scan.status_code == 202, scan.text
    assert scan.json()["enqueued"] == 1
    with app.state.session_factory() as session:
        assert session.scalar(select(Document.kb_id)) == target


def test_document_chunks_are_paginated_and_access_checked(
    api: tuple[FastAPI, TestClient], admin_user: User, regular_user: User, sign_in
) -> None:
    app, client = api
    kb_id = _kb(app, "Chunks")
    sign_in(admin_user.email)
    created = _upload(client, kb_id, "chunky.pdf")
    doc_id = uuid.UUID(str(created["id"]))
    with app.state.session_factory() as session:
        version = session.scalar(
            select(DocumentVersion).where(DocumentVersion.document_id == doc_id)
        )
        assert version is not None
        for seq in range(3):
            session.add(
                Chunk(
                    version_id=version.id,
                    seq=seq,
                    text=f"chunk {seq}",
                    page_start=1,
                    page_end=2,
                )
            )
        document = session.get(Document, doc_id)
        assert document is not None
        document.active_version_id = version.id
        session.commit()

    page = client.get(f"/api/v1/documents/{doc_id}/chunks?limit=2")
    assert page.status_code == 200, page.text
    body = page.json()
    assert body["total"] == 3
    assert body["limit"] == 2
    assert [item["seq"] for item in body["items"]] == [0, 1]
    assert body["items"][0]["text"] == "chunk 0"
    summary = body["summary"]
    assert summary["total"] == 3
    assert summary["total_chars"] == len("chunk 0") * 3
    assert summary["average_chars"] == len("chunk 0")
    assert summary["min_chars"] == summary["max_chars"] == len("chunk 0")
    assert summary["page_start"] == 1 and summary["page_end"] == 2
    second = client.get(f"/api/v1/documents/{doc_id}/chunks?limit=2&offset=2").json()
    assert [item["seq"] for item in second["items"]] == [2]

    sign_in(regular_user.email)
    assert client.get(f"/api/v1/documents/{doc_id}/chunks").status_code == 404


def test_web_captures_requires_admin_and_reports_manifest(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    regular_user: User,
    sign_in,
    test_settings,
) -> None:
    _app, client = api
    assert client.get("/api/v1/documents/web-captures").status_code == 401
    sign_in(regular_user.email)
    assert client.get("/api/v1/documents/web-captures").status_code == 403
    sign_in(admin_user.email)
    empty = client.get("/api/v1/documents/web-captures")
    assert empty.status_code == 200
    assert empty.json()["available"] is False

    websites = test_settings.documents_dir.parent / "websites"
    websites.mkdir(parents=True)
    (websites / "manifest.json").write_text(
        json.dumps(
            {
                "base": "https://lda.gop.pk",
                "fetched_at": "2026-12-10T00:00:00+00:00",
                "pages": [{"url": "https://lda.gop.pk/"}],
                "documents": [
                    {
                        "filename": "NOC.pdf",
                        "heading": "One Window Application Forms",
                        "status": 200,
                        "bytes": 10,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    captured = client.get("/api/v1/documents/web-captures")
    assert captured.status_code == 200
    body = captured.json()
    assert body["available"] is True
    assert body["page_count"] == 1
    assert body["document_count"] == 1
    assert body["documents"][0]["filename"] == "NOC.pdf"

    lda_documents = test_settings.lda_documents_dir
    lda_documents.mkdir(parents=True)
    (lda_documents / "staged.pdf").write_bytes(b"%PDF-1.4 staged document")
    local = client.get("/api/v1/documents/web-captures").json()
    assert local["document_count"] == 2
    staged = local["documents"][1]
    assert staged["filename"] == "staged.pdf"
    assert staged["heading"] == "LDA documents"
    assert staged["document_id"] is None
    assert staged["document_status"] is None


def test_web_ingest_registers_pages_and_files_and_is_idempotent(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    regular_user: User,
    sign_in,
    test_settings,
    processing_queue,
) -> None:
    app, client = api
    kb_id = _kb(app, "LDA Website")
    body = {"kb_id": str(kb_id)}
    assert client.post("/api/v1/documents/web-ingest", json=body).status_code == 401
    sign_in(regular_user.email)
    assert client.post("/api/v1/documents/web-ingest", json=body).status_code == 403
    sign_in(admin_user.email)
    missing = client.post("/api/v1/documents/web-ingest", json=body)
    assert missing.status_code == 409

    websites = test_settings.documents_dir.parent / "websites"
    (websites / "normalized").mkdir(parents=True)
    (websites / "downloads" / "files").mkdir(parents=True)
    (websites / "normalized" / "home.txt").write_text(
        "The Lahore Development Authority publishes its public notices here.",
        encoding="utf-8",
    )
    (websites / "downloads" / "files" / "NOC.pdf").write_bytes(PDF_BYTES)
    (websites / "manifest.json").write_text(
        json.dumps(
            {
                "base": "https://lda.gop.pk",
                "fetched_at": "2026-12-10T00:00:00+00:00",
                "pages": [
                    {
                        "url": "https://lda.gop.pk/",
                        "slug": "home",
                        "title": "Lahore Development Authority",
                        "headings": ["Public Notices", "Sifting Status"],
                        "text": "normalized/home.txt",
                    }
                ],
                "documents": [
                    {
                        "filename": "NOC.pdf",
                        "heading": "One Window Application Forms",
                        "url": "https://lda.gop.pk/downloads/owc-form/NOC.pdf",
                        "status": 200,
                        "path": "downloads/files/NOC.pdf",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )

    response = client.post("/api/v1/documents/web-ingest", json=body)
    assert response.status_code == 202
    assert response.json() == {
        "pages_queued": 1,
        "documents_queued": 1,
        "updated": 0,
        "skipped": 0,
    }
    assert [step for _version, step in processing_queue.calls] == ["VALIDATE", "VALIDATE"]

    listing = client.get("/api/v1/documents").json()
    assert listing["total"] == 2
    by_name = {item["filename"]: item for item in listing["items"]}
    assert by_name["home.txt"]["source_url"] == "https://lda.gop.pk/"
    assert by_name["home.txt"]["title"] == "Public Notices"
    assert by_name["NOC.pdf"]["source_url"].endswith("/NOC.pdf")
    assert by_name["NOC.pdf"]["title"] == "NOC"
    assert by_name["NOC.pdf"]["status"] == "DISCOVERED"

    again = client.post("/api/v1/documents/web-ingest", json=body)
    assert again.status_code == 202
    assert again.json() == {
        "pages_queued": 0,
        "documents_queued": 0,
        "updated": 0,
        "skipped": 2,
    }
    assert len(processing_queue.calls) == 2
    assert client.get("/api/v1/documents").json()["total"] == 2

    # A changed capture keeps the same document and adds an immutable version
    # instead of registering the same source URL twice.
    (websites / "normalized" / "home.txt").write_text(
        "The Lahore Development Authority publishes updated public notices here.",
        encoding="utf-8",
    )
    refreshed = client.post("/api/v1/documents/web-ingest", json=body)
    assert refreshed.status_code == 202
    assert refreshed.json() == {
        "pages_queued": 0,
        "documents_queued": 0,
        "updated": 1,
        "skipped": 1,
    }
    assert len(processing_queue.calls) == 3
    listing = client.get("/api/v1/documents").json()
    assert listing["total"] == 2
    home = next(item for item in listing["items"] if item["filename"] == "home.txt")
    versions = client.get(f"/api/v1/documents/{home['id']}/versions").json()
    assert [item["version_no"] for item in versions] == [1, 2]
