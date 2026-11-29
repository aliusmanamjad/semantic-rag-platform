"""B3 integration tests for the worker pipeline against real Postgres."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.db.enums import DocumentStatus, JobStatus, JobStep, KBAccessLevel, PageClass
from app.db.models.auth import User
from app.db.models.catalog import (
    DocumentVersion,
    KnowledgeBase,
    PageExtraction,
    ProcessingJob,
)
from app.services.processing import ProcessingService
from rag.domain.errors import ProcessingError
from rag.extraction import PyMuPdfExtractor
from tests.conftest import RecordingQueue
from tests.fixtures.generate import generate_all
from tests.unit.test_b3_processing import FakeOcrEngine

pytestmark = pytest.mark.integration


@pytest.fixture
def fixtures(tmp_path: Path) -> Path:
    directory = tmp_path / "fixtures"
    generate_all(directory)
    return directory


@pytest.fixture
def service(
    api: tuple[FastAPI, TestClient],
    test_settings: Settings,
    processing_queue: RecordingQueue,
) -> ProcessingService:
    app, _ = api
    return ProcessingService(
        test_settings,
        app.state.session_factory,
        PyMuPdfExtractor(),
        FakeOcrEngine(),
        processing_queue,
    )


def _version_id(app: FastAPI, document_id: uuid.UUID) -> uuid.UUID:
    with app.state.session_factory() as session:
        value = session.scalar(
            select(DocumentVersion.id).where(DocumentVersion.document_id == document_id)
        )
    assert value is not None
    return value


def _state(app: FastAPI, version_id: uuid.UUID) -> tuple[DocumentStatus, int | None, str | None]:
    with app.state.session_factory() as session:
        version = session.get(DocumentVersion, version_id)
        assert version is not None
        return version.status, version.page_count, version.text_sha256


def _job_status(app: FastAPI, version_id: uuid.UUID, step: JobStep) -> JobStatus:
    with app.state.session_factory() as session:
        value = session.scalar(
            select(ProcessingJob.status).where(
                ProcessingJob.version_id == version_id, ProcessingJob.step == step
            )
        )
    assert value is not None
    return value


def _upload(
    app: FastAPI,
    client: TestClient,
    fixtures: Path,
    name: str,
) -> uuid.UUID:
    with app.state.session_factory() as session:
        kb = KnowledgeBase(name=f"KB-{name}", access_level=KBAccessLevel.PRIVATE)
        session.add(kb)
        session.commit()
        session.refresh(kb)
        kb_id = kb.id
    response = client.post(
        "/api/v1/documents",
        files={"file": (name, (fixtures / name).read_bytes(), "application/pdf")},
        data={"kb_id": str(kb_id)},
    )
    assert response.status_code == 202, response.text
    document_id = uuid.UUID(response.json()["id"])
    return _version_id(app, document_id)


def _sign_in(client: TestClient, admin_user: User, sign_in) -> None:
    sign_in(admin_user.email)


def test_digital_pipeline_reaches_duplicate_check_without_ocr(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    processing_queue: RecordingQueue,
    service: ProcessingService,
    fixtures: Path,
    test_settings: Settings,
) -> None:
    app, client = api
    _sign_in(client, admin_user, sign_in)
    version_id = _upload(app, client, fixtures, "digital.pdf")
    assert processing_queue.calls[-1] == (str(version_id), JobStep.VALIDATE.value)

    service.run_step(version_id, JobStep.VALIDATE)
    assert _state(app, version_id)[0] is DocumentStatus.EXTRACTING
    assert processing_queue.calls[-1] == (str(version_id), JobStep.EXTRACT.value)

    service.run_step(version_id, JobStep.EXTRACT)
    assert _state(app, version_id)[0] is DocumentStatus.NORMALIZING
    assert processing_queue.calls[-1] == (str(version_id), JobStep.NORMALIZE.value)

    service.run_step(version_id, JobStep.NORMALIZE)
    status, page_count, text_sha256 = _state(app, version_id)
    assert status is DocumentStatus.DUPLICATE_CHECK
    assert page_count == 1
    assert text_sha256 is not None
    assert _job_status(app, version_id, JobStep.DEDUPE) is JobStatus.PENDING

    with app.state.session_factory() as session:
        page = session.scalar(select(PageExtraction).where(PageExtraction.version_id == version_id))
        assert page is not None
        assert page.page_class is PageClass.NATIVE
        assert page.ocr_engine is None
        text_path = test_settings.extracted_dir / Path(page.text_path).relative_to("extracted")
        assert "Digital invoice" in text_path.read_text(encoding="utf-8")
        assert (
            test_settings.extracted_dir / str(version_id) / "normalized" / "canonical.txt"
        ).is_file()


def test_mixed_pipeline_ocr_only_flagged_page(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    processing_queue: RecordingQueue,
    service: ProcessingService,
    fixtures: Path,
    test_settings: Settings,
) -> None:
    app, client = api
    _sign_in(client, admin_user, sign_in)
    version_id = _upload(app, client, fixtures, "mixed.pdf")
    engine = service._ocr_engine
    assert isinstance(engine, FakeOcrEngine)

    service.run_step(version_id, JobStep.VALIDATE)
    service.run_step(version_id, JobStep.EXTRACT)
    assert _state(app, version_id)[0] is DocumentStatus.OCR_PENDING
    assert processing_queue.calls[-1] == (str(version_id), JobStep.OCR.value)

    # Querying the DB from inside OCR proves no transaction is held open during it.
    statuses: list[DocumentStatus] = []
    original_ocr = engine.ocr_pages

    def checking_ocr(**kwargs: object) -> object:
        statuses.append(_state(app, version_id)[0])
        return original_ocr(**kwargs)  # type: ignore[arg-type]

    engine.ocr_pages = checking_ocr  # type: ignore[method-assign]
    service.run_step(version_id, JobStep.OCR)
    assert statuses == [DocumentStatus.OCR_PROCESSING]
    assert engine.calls == [(2,)]
    assert _state(app, version_id)[0] is DocumentStatus.NORMALIZING
    assert processing_queue.calls[-1] == (str(version_id), JobStep.NORMALIZE.value)

    service.run_step(version_id, JobStep.NORMALIZE)
    canonical = (
        test_settings.extracted_dir / str(version_id) / "normalized" / "canonical.txt"
    ).read_text(encoding="utf-8")
    assert "Native page text" in canonical
    assert "OCR TEXT PAGE 2" in canonical

    with app.state.session_factory() as session:
        pages = session.scalars(
            select(PageExtraction)
            .where(PageExtraction.version_id == version_id)
            .order_by(PageExtraction.page_no)
        ).all()
        assert [page.page_no for page in pages] == [1, 2]
        assert pages[0].ocr_engine is None
        assert pages[1].ocr_engine == "fake-ocr"
        assert pages[1].ocr_version == "1.0"
        assert pages[1].ocr_languages == "eng"
        assert pages[1].ocr_at is not None
        assert (test_settings.ocr_dir / str(version_id) / f"ocr-{version_id}.pdf").is_file()
        assert str(pages[1].text_path).startswith("extracted/")


def test_corrupt_pdf_fails_validation_and_retry_requeues(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    processing_queue: RecordingQueue,
    service: ProcessingService,
    fixtures: Path,
) -> None:
    app, client = api
    _sign_in(client, admin_user, sign_in)
    version_id = _upload(app, client, fixtures, "corrupt.pdf")

    with pytest.raises(ProcessingError):
        service.run_step(version_id, JobStep.VALIDATE)
    assert _state(app, version_id)[0] is DocumentStatus.FAILED
    assert _job_status(app, version_id, JobStep.VALIDATE) is JobStatus.FAILED

    document_id = next(
        uuid.UUID(item["id"])
        for item in client.get("/api/v1/documents").json()["items"]
        if item["status"] == "FAILED"
    )
    response = client.post(f"/api/v1/documents/{document_id}/retry")
    assert response.status_code == 202, response.text
    assert processing_queue.calls[-1] == (str(version_id), JobStep.VALIDATE.value)


def test_completed_step_cannot_be_replayed(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service: ProcessingService,
    fixtures: Path,
) -> None:
    app, client = api
    _sign_in(client, admin_user, sign_in)
    version_id = _upload(app, client, fixtures, "digital.pdf")
    service.run_step(version_id, JobStep.VALIDATE)
    with pytest.raises(ProcessingError):
        service.run_step(version_id, JobStep.VALIDATE)
    assert _job_status(app, version_id, JobStep.VALIDATE) is JobStatus.SUCCEEDED
    assert _state(app, version_id)[0] is DocumentStatus.EXTRACTING


def test_unsupported_step_is_rejected(
    service: ProcessingService,
) -> None:
    with pytest.raises(ProcessingError):
        service.run_step(uuid.uuid4(), JobStep.INDEX)
