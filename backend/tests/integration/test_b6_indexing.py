"""B6 integration tests: embedding persistence, indexing and retry."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.db.enums import DocumentStatus, JobStep, KBAccessLevel
from app.db.models.auth import User
from app.db.models.catalog import Document, KnowledgeBase
from app.db.models.rag import Chunk, ChunkEmbedding
from app.services.processing import ProcessingService
from rag.domain.errors import ProcessingError, ServiceUnavailableError
from rag.extraction import PyMuPdfExtractor
from tests.b6_support import FakeEmbeddingProvider
from tests.conftest import RecordingQueue
from tests.fixtures.generate import generate_all
from tests.integration.b4_support import process, status, upload
from tests.unit.test_b3_processing import FakeOcrEngine

pytestmark = pytest.mark.integration


@pytest.fixture
def fixtures(tmp_path: Path) -> Path:
    directory = tmp_path / "fixtures"
    generate_all(directory)
    return directory


@pytest.fixture
def b6_settings(test_settings: Settings) -> Settings:
    return test_settings.model_copy(
        update={
            "chunk_size_chars": 120,
            "chunk_overlap_chars": 20,
            "embedding_batch_size": 1,
        }
    )


@pytest.fixture
def embedder(b6_settings: Settings) -> FakeEmbeddingProvider:
    return FakeEmbeddingProvider(b6_settings.embedding_model, b6_settings.embedding_dim)


@pytest.fixture
def service(
    api: tuple[FastAPI, TestClient],
    b6_settings: Settings,
    processing_queue: RecordingQueue,
    embedder: FakeEmbeddingProvider,
) -> ProcessingService:
    app, _ = api
    return ProcessingService(
        b6_settings,
        app.state.session_factory,
        PyMuPdfExtractor(),
        FakeOcrEngine(),
        processing_queue,
        embedder,
    )


def _kb_id(app: FastAPI, name: str) -> uuid.UUID:
    with app.state.session_factory() as session:
        record = KnowledgeBase(name=name, access_level=KBAccessLevel.PRIVATE)
        session.add(record)
        session.commit()
        session.refresh(record)
        return record.id


def _chunks_to_embed(service: ProcessingService, version_id: uuid.UUID) -> None:
    process(service, version_id)
    service.run_step(version_id, JobStep.CHUNK)


def _embeddings(app: FastAPI, version_id: uuid.UUID) -> list[ChunkEmbedding]:
    with app.state.session_factory() as session:
        return list(
            session.scalars(
                select(ChunkEmbedding)
                .join(Chunk, Chunk.id == ChunkEmbedding.chunk_id)
                .where(Chunk.version_id == version_id)
            )
        )


def _chunk_count(app: FastAPI, version_id: uuid.UUID) -> int:
    with app.state.session_factory() as session:
        return int(
            session.scalar(
                select(func.count()).select_from(Chunk).where(Chunk.version_id == version_id)
            )
            or 0
        )


def test_embed_and_index_activate_version(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service: ProcessingService,
    processing_queue: RecordingQueue,
    fixtures: Path,
    b6_settings: Settings,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = _kb_id(app, "IndexKB")
    document_id, version_id = upload(app, client, fixtures, "dup-base.pdf", knowledge_base)
    _chunks_to_embed(service, version_id)
    assert processing_queue.calls[-1] == (str(version_id), JobStep.EMBED.value)

    service.run_step(version_id, JobStep.EMBED)

    assert status(app, version_id)[0] is DocumentStatus.INDEXING
    assert processing_queue.calls[-1] == (str(version_id), JobStep.INDEX.value)
    rows = _embeddings(app, version_id)
    assert len(rows) > 1
    assert all(row.model_id == b6_settings.embedding_model for row in rows)
    assert all(len(row.embedding) == b6_settings.embedding_dim for row in rows)

    service.run_step(version_id, JobStep.INDEX)

    version_status, document_status, _ = status(app, version_id)
    assert version_status is DocumentStatus.INDEXED
    assert document_status is DocumentStatus.INDEXED
    with app.state.session_factory() as session:
        active = session.scalar(
            select(Document.active_version_id).where(Document.id == document_id)
        )
    assert active == version_id


def test_index_refuses_mismatched_counts_and_retry_recovers(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service: ProcessingService,
    processing_queue: RecordingQueue,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = _kb_id(app, "IndexMismatchKB")
    document_id, version_id = upload(app, client, fixtures, "dup-base.pdf", knowledge_base)
    _chunks_to_embed(service, version_id)
    service.run_step(version_id, JobStep.EMBED)

    with app.state.session_factory() as session:
        session.execute(delete(ChunkEmbedding))
        session.commit()

    with pytest.raises(ProcessingError):
        service.run_step(version_id, JobStep.INDEX)
    assert status(app, version_id)[0] is DocumentStatus.FAILED

    response = client.post(f"/api/v1/documents/{document_id}/retry")
    assert response.status_code == 202, response.text
    assert processing_queue.calls[-1] == (str(version_id), JobStep.EMBED.value)
    service.run_step(version_id, JobStep.EMBED)
    service.run_step(version_id, JobStep.INDEX)
    assert status(app, version_id)[0] is DocumentStatus.INDEXED


def test_failed_embed_retries_from_embedding_state(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    b6_settings: Settings,
    processing_queue: RecordingQueue,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = _kb_id(app, "EmbedRetryKB")
    document_id, version_id = upload(app, client, fixtures, "dup-base.pdf", knowledge_base)
    factory: sessionmaker[Session] = app.state.session_factory
    failing = FakeEmbeddingProvider(
        b6_settings.embedding_model, b6_settings.embedding_dim, fail_times=1
    )
    failing_service = ProcessingService(
        b6_settings, factory, PyMuPdfExtractor(), FakeOcrEngine(), processing_queue, failing
    )
    _chunks_to_embed(failing_service, version_id)

    with pytest.raises(ServiceUnavailableError):
        failing_service.run_step(version_id, JobStep.EMBED)
    assert status(app, version_id)[0] is DocumentStatus.FAILED
    assert not _embeddings(app, version_id)

    response = client.post(f"/api/v1/documents/{document_id}/retry")
    assert response.status_code == 202, response.text
    assert processing_queue.calls[-1] == (str(version_id), JobStep.EMBED.value)
    service = ProcessingService(
        b6_settings,
        factory,
        PyMuPdfExtractor(),
        FakeOcrEngine(),
        processing_queue,
        FakeEmbeddingProvider(b6_settings.embedding_model, b6_settings.embedding_dim),
    )
    service.run_step(version_id, JobStep.EMBED)
    service.run_step(version_id, JobStep.INDEX)
    assert status(app, version_id)[0] is DocumentStatus.INDEXED


def test_partial_embedding_batches_are_resumed_on_retry(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    b6_settings: Settings,
    processing_queue: RecordingQueue,
    fixtures: Path,
) -> None:
    class FailAfterFirstBatch(FakeEmbeddingProvider):
        def __init__(self) -> None:
            super().__init__(b6_settings.embedding_model, b6_settings.embedding_dim)
            self.batch_calls = 0

        def embed_passages(self, texts) -> tuple[tuple[float, ...], ...]:
            self.batch_calls += 1
            if self.batch_calls > 1:
                raise ServiceUnavailableError("Injected second-batch failure.")
            return super().embed_passages(texts)

    app, client = api
    sign_in(admin_user.email)
    knowledge_base = _kb_id(app, "BatchRecoveryKB")
    document_id, version_id = upload(app, client, fixtures, "dup-base.pdf", knowledge_base)
    factory: sessionmaker[Session] = app.state.session_factory
    failing = FailAfterFirstBatch()
    _chunks_to_embed(
        ProcessingService(
            b6_settings, factory, PyMuPdfExtractor(), FakeOcrEngine(), processing_queue, failing
        ),
        version_id,
    )

    with pytest.raises(ServiceUnavailableError):
        service_for_embed = ProcessingService(
            b6_settings, factory, PyMuPdfExtractor(), FakeOcrEngine(), processing_queue, failing
        )
        service_for_embed.run_step(version_id, JobStep.EMBED)
    partial = len(_embeddings(app, version_id))
    total = _chunk_count(app, version_id)
    assert 0 < partial < total

    response = client.post(f"/api/v1/documents/{document_id}/retry")
    assert response.status_code == 202, response.text
    recovered = ProcessingService(
        b6_settings,
        factory,
        PyMuPdfExtractor(),
        FakeOcrEngine(),
        processing_queue,
        FakeEmbeddingProvider(b6_settings.embedding_model, b6_settings.embedding_dim),
    )
    recovered.run_step(version_id, JobStep.EMBED)
    assert len(_embeddings(app, version_id)) == total
    recovered.run_step(version_id, JobStep.INDEX)
    assert status(app, version_id)[0] is DocumentStatus.INDEXED
