"""B5 integration tests: CHUNK orchestration, review hand-off and retry."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.db.enums import DocumentStatus, JobStep
from app.db.models.auth import User
from app.db.models.catalog import PageExtraction
from app.db.models.rag import Chunk
from app.services.artifact_paths import resolved_artifact
from app.services.chunk_store import persist_chunks
from app.services.processing import ProcessingService
from rag.domain.chunking import Chunk as ChunkValue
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
def chunk_settings(test_settings: Settings) -> Settings:
    return test_settings.model_copy(update={"chunk_size_chars": 120, "chunk_overlap_chars": 20})


@pytest.fixture
def service(
    api: tuple[FastAPI, TestClient],
    chunk_settings: Settings,
    processing_queue: RecordingQueue,
) -> ProcessingService:
    app, _ = api
    return ProcessingService(
        chunk_settings,
        app.state.session_factory,
        PyMuPdfExtractor(),
        FakeOcrEngine(),
        processing_queue,
    )


def chunks(app: FastAPI, version_id: uuid.UUID) -> list[Chunk]:
    with app.state.session_factory() as session:
        return list(
            session.scalars(select(Chunk).where(Chunk.version_id == version_id).order_by(Chunk.seq))
        )


def test_approved_document_is_chunked_then_moves_to_embedding(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service: ProcessingService,
    processing_queue: RecordingQueue,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = kb_id(app, "ChunkKB")
    _, version_id = upload(app, client, fixtures, "dup-base.pdf", knowledge_base)

    process(service, version_id)
    assert processing_queue.calls[-1] == (str(version_id), JobStep.CHUNK.value)

    service.run_step(version_id, JobStep.CHUNK)

    assert status(app, version_id)[0] is DocumentStatus.EMBEDDING
    rows = chunks(app, version_id)
    assert len(rows) > 1
    assert [row.seq for row in rows] == list(range(len(rows)))
    assert all(row.text and len(row.text) <= 120 for row in rows)
    assert all((row.page_start, row.page_end) == (1, 1) for row in rows)


def test_review_approval_enqueues_chunking(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service: ProcessingService,
    processing_queue: RecordingQueue,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = kb_id(app, "ChunkReviewKB")
    _, base = upload(app, client, fixtures, "dup-base.pdf", knowledge_base)
    _, renamed = upload(app, client, fixtures, "dup-renamed.pdf", knowledge_base)
    process(service, base)
    process(service, renamed)

    candidate = candidates(app, renamed)[0]
    decision = client.post(
        f"/api/v1/duplicates/{candidate.id}/decision", json={"outcome": "APPROVED"}
    )
    assert decision.status_code == 200, decision.text
    assert processing_queue.calls[-1] == (str(renamed), JobStep.CHUNK.value)
    assert status(app, renamed)[0] is DocumentStatus.APPROVED

    service.run_step(renamed, JobStep.CHUNK)
    assert status(app, renamed)[0] is DocumentStatus.EMBEDDING
    assert chunks(app, renamed)


def test_review_rejection_never_enqueues_chunking(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service: ProcessingService,
    processing_queue: RecordingQueue,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = kb_id(app, "ChunkRejectKB")
    _, base = upload(app, client, fixtures, "dup-base.pdf", knowledge_base)
    _, renamed = upload(app, client, fixtures, "dup-renamed.pdf", knowledge_base)
    process(service, base)
    process(service, renamed)
    before = len(processing_queue.calls)

    candidate = candidates(app, renamed)[0]
    decision = client.post(
        f"/api/v1/duplicates/{candidate.id}/decision", json={"outcome": "REJECTED"}
    )

    assert decision.status_code == 200, decision.text
    assert len(processing_queue.calls) == before
    assert status(app, renamed)[0] is DocumentStatus.REJECTED
    assert not chunks(app, renamed)


def test_failed_chunk_retry_is_idempotent(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service: ProcessingService,
    chunk_settings: Settings,
    processing_queue: RecordingQueue,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = kb_id(app, "ChunkRetryKB")
    document_id, version_id = upload(app, client, fixtures, "dup-base.pdf", knowledge_base)
    process(service, version_id)

    with app.state.session_factory() as session:
        row = session.scalar(select(PageExtraction).where(PageExtraction.version_id == version_id))
        assert row is not None
        path = resolved_artifact(row.text_path, chunk_settings)
    saved = path.read_bytes()
    path.unlink()
    try:
        with pytest.raises(ProcessingError):
            service.run_step(version_id, JobStep.CHUNK)
    finally:
        path.write_bytes(saved)

    assert status(app, version_id)[0] is DocumentStatus.FAILED
    response = client.post(f"/api/v1/documents/{document_id}/retry")
    assert response.status_code == 202, response.text
    assert processing_queue.calls[-1] == (str(version_id), JobStep.CHUNK.value)
    service.run_step(version_id, JobStep.CHUNK)

    rows = chunks(app, version_id)
    assert len(rows) > 1
    values = [
        ChunkValue(row.version_id, row.seq, row.text, row.page_start, row.page_end) for row in rows
    ]
    assert persist_chunks(app.state.session_factory, version_id, values) == len(rows)
    assert len(chunks(app, version_id)) == len(rows)
