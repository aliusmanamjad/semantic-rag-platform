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
from app.db.models.rag import DuplicateCandidate


def _kb(app: FastAPI, name: str) -> uuid.UUID:
    with app.state.session_factory() as session:
        record = KnowledgeBase(name=name, access_level=KBAccessLevel.PRIVATE)
        session.add(record)
        session.commit()
        session.refresh(record)
        return record.id


def _document(
    app: FastAPI,
    kb_id: uuid.UUID,
    name: str,
    *,
    status: DocumentStatus = DocumentStatus.FAILED,
    source_url: str | None = None,
    archived: bool = False,
) -> tuple[uuid.UUID, uuid.UUID]:
    with app.state.session_factory() as session:
        document = Document(
            kb_id=kb_id,
            title=name.removesuffix(".pdf"),
            filename=name,
            status=status,
            source_url=source_url,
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
            page_count=4,
        )
        session.add(version)
        session.commit()
        return document.id, version.id


def _page(
    app: FastAPI,
    version_id: uuid.UUID,
    page_no: int,
    page_class: PageClass,
) -> None:
    with app.state.session_factory() as session:
        session.add(
            PageExtraction(
                version_id=version_id,
                page_no=page_no,
                page_class=page_class,
                method="PYMUPDF",
                char_count=4,
            )
        )
        session.commit()


def _job(
    app: FastAPI,
    version_id: uuid.UUID,
    step: JobStep,
    attempt: int,
    status: JobStatus,
    *,
    error: str | None = None,
) -> None:
    with app.state.session_factory() as session:
        session.add(
            ProcessingJob(
                version_id=version_id,
                step=step,
                status=status,
                attempt=attempt,
                error_code=error,
                error_message=error,
                finished_at=datetime.now(UTC) if status is JobStatus.FAILED else None,
            )
        )
        session.commit()


def _seed_attention(app: FastAPI) -> tuple[uuid.UUID, uuid.UUID]:
    kb_id = _kb(app, "Attention scope")
    ocr_doc, ocr_version = _document(
        app,
        kb_id,
        "scanned.pdf",
        status=DocumentStatus.OCR_PROCESSING,
        source_url="https://lda.gop.pk/scanned.pdf",
    )
    _page(app, ocr_version, 1, PageClass.OCR_REQUIRED)
    _page(app, ocr_version, 3, PageClass.UNCERTAIN)
    _page(app, ocr_version, 4, PageClass.NATIVE)
    archived_doc, archived_version = _document(
        app, kb_id, "archived.pdf", archived=True, status=DocumentStatus.OCR_PROCESSING
    )
    _page(app, archived_version, 1, PageClass.OCR_REQUIRED)
    _ = archived_doc

    failed_doc, failed_version = _document(app, kb_id, "failed.pdf")
    _job(app, failed_version, JobStep.EXTRACT, 1, JobStatus.FAILED, error="PYMUPDF_ERROR")
    _job(app, failed_version, JobStep.EXTRACT, 2, JobStatus.FAILED, error="LATEST_ERROR")
    indexed_doc, indexed_version = _document(
        app, kb_id, "indexed.pdf", status=DocumentStatus.INDEXED
    )
    _job(app, indexed_version, JobStep.INDEX, 1, JobStatus.FAILED, error="OLD_FAILURE")
    _ = indexed_doc
    return ocr_doc, failed_doc


def test_attention_queues_require_reviewer(
    api: tuple[FastAPI, TestClient],
    reviewer_user: User,
    admin_user: User,
    regular_user: User,
    sign_in,
) -> None:
    _app, client = api
    for path in ("/api/v1/documents/attention/ocr", "/api/v1/documents/attention/failed-jobs"):
        client.cookies.clear()
        assert client.get(path).status_code == 401
        sign_in(regular_user.email)
        assert client.get(path).status_code == 403
        sign_in(reviewer_user.email)
        assert client.get(path).status_code == 200
        sign_in(admin_user.email)
        assert client.get(path).status_code == 200


def test_ocr_queue_groups_pages_and_excludes_archived(
    api: tuple[FastAPI, TestClient],
    reviewer_user: User,
    sign_in,
) -> None:
    app, client = api
    document_id, _ = _seed_attention(app)
    sign_in(reviewer_user.email)

    response = client.get("/api/v1/documents/attention/ocr")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    item = body["items"][0]
    assert item["document_id"] == str(document_id)
    assert item["ocr_pages"] == 2
    assert item["page_numbers"] == [1, 3]
    assert item["source_url"] == "https://lda.gop.pk/scanned.pdf"


def test_failed_queue_shows_latest_attempt_for_current_failures(
    api: tuple[FastAPI, TestClient],
    reviewer_user: User,
    sign_in,
) -> None:
    app, client = api
    _, failed_document_id = _seed_attention(app)
    sign_in(reviewer_user.email)

    response = client.get("/api/v1/documents/attention/failed-jobs")
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    item = body["items"][0]
    assert item["document_id"] == str(failed_document_id)
    assert item["step"] == "EXTRACT"
    assert item["attempt"] == 2
    assert item["error_code"] == "LATEST_ERROR"


def test_document_detail_reports_provenance_and_duplicate_context(
    api: tuple[FastAPI, TestClient],
    reviewer_user: User,
    sign_in,
) -> None:
    app, client = api
    kb_id = _kb(app, "Provenance scope")
    document_id, _ = _document(
        app,
        kb_id,
        "notice.pdf",
        status=DocumentStatus.INDEXED,
        source_url="https://lda.gop.pk/notice",
    )
    sign_in(reviewer_user.email)

    detail = client.get(f"/api/v1/documents/{document_id}")
    assert detail.status_code == 200
    provenance = detail.json()["provenance"]
    assert provenance["kind"] == "web"
    assert provenance["source_url"] == "https://lda.gop.pk/notice"
    assert provenance["original_filename"] == "notice.pdf"

    with app.state.session_factory() as session:
        version = session.scalar(
            select(DocumentVersion).where(DocumentVersion.document_id == document_id)
        )
        other = Document(
            kb_id=kb_id,
            title="Copy",
            filename="copy.pdf",
            status=DocumentStatus.DISCOVERED,
            source_url="https://lda.gop.pk/copy",
        )
        session.add(other)
        session.flush()
        other_version = DocumentVersion(
            document_id=other.id,
            version_no=1,
            status=DocumentStatus.DISCOVERED,
            sha256="copy-digest",
            file_path="bb/copy.pdf",
        )
        session.add(other_version)
        session.flush()
        assert version is not None
        session.add(
            DuplicateCandidate(
                source_version_id=version.id,
                matched_version_id=other_version.id,
                level=DuplicateLevel.L3_NEAR,
                score=0.8,
            )
        )
        session.commit()
        other_id = other.id

    duplicates = client.get("/api/v1/duplicates")
    assert duplicates.status_code == 200
    candidate = duplicates.json()["items"][0]
    assert candidate["source_document_id"] == str(document_id)
    assert candidate["matched_document_id"] == str(other_id)
    assert candidate["source_url"] == "https://lda.gop.pk/notice"
    assert candidate["matched_url"] == "https://lda.gop.pk/copy"
