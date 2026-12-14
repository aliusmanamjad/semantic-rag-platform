from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.enums import (
    DocumentStatus,
    DuplicateLevel,
    JobStatus,
    JobStep,
    KBAccessLevel,
    PageClass,
)
from app.db.models.auth import User
from app.db.models.catalog import (
    Document,
    DocumentVersion,
    KnowledgeBase,
    PageExtraction,
    ProcessingJob,
)
from app.db.models.rag import DuplicateCandidate, DuplicateDecision

PDF_BYTES = b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n%%EOF\n"


def _kb(app: FastAPI, name: str, level: KBAccessLevel = KBAccessLevel.PRIVATE) -> uuid.UUID:
    with app.state.session_factory() as session:
        record = KnowledgeBase(name=name, access_level=level)
        session.add(record)
        session.commit()
        session.refresh(record)
        return record.id


def _document(
    app: FastAPI,
    kb_id: uuid.UUID,
    name: str = "guide.pdf",
    *,
    status: DocumentStatus = DocumentStatus.DISCOVERED,
    archived: bool = False,
) -> uuid.UUID:
    with app.state.session_factory() as session:
        document = Document(
            kb_id=kb_id,
            title=name.removesuffix(".pdf"),
            filename=name,
            status=status,
            archived_at=datetime.now(UTC) if archived else None,
        )
        session.add(document)
        session.flush()
        version = DocumentVersion(
            document_id=document.id,
            version_no=1,
            status=status,
            sha256=f"digest-{document.id}",
            file_path="aa/digest.pdf",
        )
        session.add(version)
        session.flush()
        session.add(
            ProcessingJob(version_id=version.id, step=JobStep.VALIDATE, status=JobStatus.PENDING)
        )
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
        return document.id


def _candidate(app: FastAPI) -> uuid.UUID:
    with app.state.session_factory() as session:
        kb = KnowledgeBase(name="Reviewer dupes", access_level=KBAccessLevel.PRIVATE)
        session.add(kb)
        session.flush()
        versions = []
        for index in range(2):
            document = Document(
                kb_id=kb.id,
                title=f"Doc {index}",
                filename=f"doc-{index}.pdf",
                status=DocumentStatus.DISCOVERED,
            )
            session.add(document)
            session.flush()
            version = DocumentVersion(
                document_id=document.id,
                version_no=1,
                status=DocumentStatus.DISCOVERED,
                sha256=f"reviewer-digest-{index}",
                file_path="aa/digest.pdf",
            )
            session.add(version)
            session.flush()
            versions.append(version)
        candidate = DuplicateCandidate(
            source_version_id=versions[0].id,
            matched_version_id=versions[1].id,
            level=DuplicateLevel.L1_EXACT,
            score=1.0,
        )
        session.add(candidate)
        session.commit()
        session.refresh(candidate)
        return candidate.id


def test_reviewer_reads_all_documents_and_review_surfaces(
    api: tuple[FastAPI, TestClient],
    reviewer_user: User,
    regular_user: User,
    sign_in,
) -> None:
    app, client = api
    kb_id = _kb(app, "Private review scope")
    doc_id = _document(app, kb_id)
    archived_id = _document(app, kb_id, "archived.pdf", archived=True)

    assert client.get("/api/v1/documents").status_code == 401
    sign_in(reviewer_user.email)

    listed = client.get("/api/v1/documents")
    assert listed.status_code == 200
    assert {item["id"] for item in listed.json()["items"]} == {str(doc_id)}
    included = client.get("/api/v1/documents", params={"include_archived": "true"})
    assert included.status_code == 200
    assert {item["id"] for item in included.json()["items"]} == {str(doc_id), str(archived_id)}

    detail = client.get(f"/api/v1/documents/{doc_id}")
    assert detail.status_code == 200
    assert len(detail.json()["jobs"]) == 1
    assert len(detail.json()["page_extractions"]) == 1
    assert client.get(f"/api/v1/documents/{archived_id}").status_code == 200
    assert client.get(f"/api/v1/documents/{doc_id}/versions").status_code == 200
    assert client.get(f"/api/v1/documents/{doc_id}/jobs").status_code == 200

    assert client.get("/api/v1/admin/stats").status_code == 200
    assert client.get("/api/v1/audit-logs").status_code == 200
    assert client.get("/api/v1/duplicates").status_code == 200
    assert client.get("/api/v1/documents/web-captures").status_code == 200
    kbs = client.get("/api/v1/knowledge-bases")
    assert kbs.status_code == 200
    assert [item["id"] for item in kbs.json()] == [str(kb_id)]

    sign_in(regular_user.email)
    assert client.get("/api/v1/documents").json()["total"] == 0
    assert client.get(f"/api/v1/documents/{doc_id}").status_code == 404
    assert client.get("/api/v1/audit-logs").status_code == 403


def test_reviewer_decides_duplicates_and_triggers_lifecycle_actions(
    api: tuple[FastAPI, TestClient],
    reviewer_user: User,
    sign_in,
) -> None:
    app, client = api
    kb_id = _kb(app, "Reviewer actions")
    candidate_id = _candidate(app)
    reprocess_id = _document(app, kb_id, "reprocess.pdf", status=DocumentStatus.INDEXED)
    retry_id = _document(app, kb_id, "retry.pdf")
    sign_in(reviewer_user.email)

    decided = client.post(
        f"/api/v1/duplicates/{candidate_id}/decision",
        json={"outcome": "REJECTED", "note": "Reviewer rejected"},
    )
    assert decided.status_code == 200
    assert decided.json()["status"] == "REJECTED"
    with app.state.session_factory() as session:
        decision = session.scalar(select(DuplicateDecision))
        assert decision is not None
        assert decision.actor_user_id == reviewer_user.id

    reprocessed = client.post(f"/api/v1/documents/{reprocess_id}/reprocess")
    assert reprocessed.status_code == 202
    versions = client.get(f"/api/v1/documents/{reprocess_id}/versions")
    assert [item["version_no"] for item in versions.json()] == [1, 2]

    with app.state.session_factory() as session:
        document = session.get(Document, retry_id)
        version = session.scalar(
            select(DocumentVersion).where(DocumentVersion.document_id == retry_id)
        )
        job = session.scalar(select(ProcessingJob).where(ProcessingJob.version_id == version.id))
        assert document is not None and version is not None and job is not None
        document.status = DocumentStatus.FAILED
        document.active_version_id = version.id
        version.status = DocumentStatus.FAILED
        job.status = JobStatus.FAILED
        session.commit()

    retried = client.post(f"/api/v1/documents/{retry_id}/retry")
    assert retried.status_code == 202
    assert retried.json()["status"] == "VALIDATING"


def test_reviewer_cannot_perform_admin_management(
    api: tuple[FastAPI, TestClient],
    reviewer_user: User,
    sign_in,
) -> None:
    app, client = api
    kb_id = _kb(app, "Admin-only actions")
    doc_id = _document(app, kb_id)
    sign_in(reviewer_user.email)

    upload = client.post(
        "/api/v1/documents",
        files={"file": ("guide.pdf", PDF_BYTES, "application/pdf")},
        data={"kb_id": str(kb_id)},
    )
    assert upload.status_code == 403
    assert client.post("/api/v1/documents/inbox-scan").status_code == 403
    assert (
        client.post("/api/v1/documents/web-ingest", json={"kb_id": str(kb_id)}).status_code == 403
    )
    assert client.delete(f"/api/v1/documents/{doc_id}").status_code == 403
    assert client.post(f"/api/v1/documents/{doc_id}/restore").status_code == 403

    assert (
        client.post(
            "/api/v1/knowledge-bases",
            json={"name": "Reviewer KB", "access_level": "private"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/knowledge-bases/{kb_id}",
            json={"name": "Renamed", "access_level": "private"},
        ).status_code
        == 403
    )
    assert client.delete(f"/api/v1/knowledge-bases/{kb_id}").status_code == 403

    assert client.get("/api/v1/users").status_code == 403
    assert (
        client.patch(f"/api/v1/users/{reviewer_user.id}", json={"role": "admin"}).status_code == 403
    )
    assert client.get("/api/v1/api-clients").status_code == 403
    assert (
        client.post(
            "/api/v1/api-clients", json={"name": "reviewer", "kb_ids": [str(kb_id)]}
        ).status_code
        == 403
    )
    assert client.delete(f"/api/v1/api-clients/{uuid.uuid4()}").status_code == 403


def test_admin_can_assign_reviewer_and_reviewer_cannot_escalate(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    regular_user: User,
    sign_in,
) -> None:
    app, client = api
    _ = app
    sign_in(admin_user.email)
    promoted = client.patch(f"/api/v1/users/{regular_user.id}", json={"role": "reviewer"})
    assert promoted.status_code == 200
    assert promoted.json()["role"] == "reviewer"

    sign_in(regular_user.email)
    assert client.get("/api/v1/duplicates").status_code == 200
    assert client.get("/api/v1/users").status_code == 403
    assert (
        client.patch(f"/api/v1/users/{regular_user.id}", json={"role": "admin"}).status_code == 403
    )
