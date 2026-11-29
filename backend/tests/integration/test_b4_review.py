"""B4 integration tests: admin review, append-only history and retry."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.db.enums import DocumentStatus, DuplicateStatus, JobStatus, JobStep
from app.db.models.auth import User
from app.db.models.catalog import ProcessingJob
from app.db.models.rag import DuplicateDecision
from app.services.artifact_paths import canonical_path
from app.services.processing import ProcessingService
from rag.domain.errors import ProcessingError
from rag.extraction import PyMuPdfExtractor
from tests.conftest import RecordingQueue
from tests.fixtures.generate import generate_all
from tests.integration.b4_support import candidates, kb_id, process, status, upload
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


def test_decisions_finalize_review_and_are_append_only(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = kb_id(app, "DecisionKB")
    _, base = upload(app, client, fixtures, "dup-base.pdf", knowledge_base)
    _, renamed = upload(app, client, fixtures, "dup-renamed.pdf", knowledge_base)
    _, near = upload(app, client, fixtures, "dup-near.pdf", knowledge_base)
    for version in (base, renamed, near):
        process(service, version)

    assert len(candidates(app, near)) == 2
    pending = next(
        item.id for item in candidates(app, near) if item.status is DuplicateStatus.PENDING
    )
    first = client.post(
        f"/api/v1/duplicates/{pending}/decision", json={"outcome": "APPROVED", "note": "Distinct"}
    )
    assert first.status_code == 200, first.text
    assert status(app, near)[0] is DocumentStatus.REVIEW_REQUIRED

    remaining = next(
        item.id for item in candidates(app, near) if item.status is DuplicateStatus.PENDING
    )
    second = client.post(f"/api/v1/duplicates/{remaining}/decision", json={"outcome": "REJECTED"})
    assert second.status_code == 200, second.text
    with app.state.session_factory() as session:
        recorded = [
            (item.outcome.value, item.candidate_id)
            for item in session.scalars(select(DuplicateDecision)).all()
        ]
        assert len(recorded) == 2, recorded
        assert {item[0] for item in recorded} == {"APPROVED", "REJECTED"}, recorded
    assert status(app, near)[:2] == (DocumentStatus.REJECTED, DocumentStatus.REJECTED)
    assert (
        client.post(
            f"/api/v1/duplicates/{pending}/decision", json={"outcome": "APPROVED"}
        ).status_code
        == 409
    )


def test_approved_decision_clears_document(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = kb_id(app, "ApproveKB")
    _, base = upload(app, client, fixtures, "dup-base.pdf", knowledge_base)
    _, renamed = upload(app, client, fixtures, "dup-renamed.pdf", knowledge_base)
    process(service, base)
    process(service, renamed)

    candidate = candidates(app, renamed)[0]
    response = client.post(
        f"/api/v1/duplicates/{candidate.id}/decision", json={"outcome": "APPROVED"}
    )
    assert response.status_code == 200, response.text
    assert status(app, renamed)[:2] == (DocumentStatus.APPROVED, DocumentStatus.APPROVED)


def test_failed_dedupe_can_be_retried(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service,
    test_settings: Settings,
    processing_queue: RecordingQueue,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = kb_id(app, "RetryKB")
    document_id, version_id = upload(app, client, fixtures, "dup-base.pdf", knowledge_base)
    process(service, version_id, dedupe=False)

    path = canonical_path(test_settings, version_id)
    saved = path.read_bytes()
    path.unlink()
    try:
        with pytest.raises(ProcessingError):
            service.run_step(version_id, JobStep.DEDUPE)
    finally:
        path.write_bytes(saved)

    assert status(app, version_id)[0] is DocumentStatus.FAILED
    with app.state.session_factory() as session:
        job = session.scalar(
            select(ProcessingJob).where(
                ProcessingJob.version_id == version_id,
                ProcessingJob.step == JobStep.DEDUPE,
                ProcessingJob.status == JobStatus.FAILED,
            )
        )
        assert job is not None

    response = client.post(f"/api/v1/documents/{document_id}/retry")
    assert response.status_code == 202, response.text
    assert processing_queue.calls[-1] == (str(version_id), JobStep.DEDUPE.value)
    service.run_step(version_id, JobStep.DEDUPE)
    assert status(app, version_id)[0] is DocumentStatus.APPROVED
    assert processing_queue.calls[-1] == (str(version_id), JobStep.CHUNK.value)
