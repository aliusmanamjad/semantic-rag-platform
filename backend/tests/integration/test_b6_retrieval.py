"""B6 integration tests: SQL-level access/status filters and retrieval."""

from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import update

from app.core.config import Settings
from app.db.enums import DocumentStatus, JobStep, KBAccessLevel
from app.db.models.auth import User
from app.db.models.catalog import Document, DocumentVersion, KnowledgeBase
from app.services.access import AccessContext
from app.services.processing import ProcessingService
from app.services.retrieval import RetrievalService
from rag.extraction import PyMuPdfExtractor
from tests.b6_support import FakeEmbeddingProvider
from tests.conftest import RecordingQueue
from tests.fixtures.generate import generate_all
from tests.integration.b4_support import process, upload
from tests.unit.test_b3_processing import FakeOcrEngine

pytestmark = pytest.mark.integration


@pytest.fixture
def fixtures(tmp_path: Path) -> Path:
    directory = tmp_path / "fixtures"
    generate_all(directory)
    return directory


@pytest.fixture
def b6_settings(test_settings: Settings) -> Settings:
    return test_settings.model_copy(update={"chunk_size_chars": 120, "chunk_overlap_chars": 20})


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


@pytest.fixture
def retrieval(
    api: tuple[FastAPI, TestClient], test_settings: Settings, embedder: FakeEmbeddingProvider
) -> RetrievalService:
    app, _ = api
    return RetrievalService(test_settings, app.state.session_factory, embedder)


def _kb_id(app: FastAPI, name: str, level: KBAccessLevel) -> uuid.UUID:
    with app.state.session_factory() as session:
        record = KnowledgeBase(name=name, access_level=level)
        session.add(record)
        session.commit()
        session.refresh(record)
        return record.id


def _index_document(
    app: FastAPI,
    client: TestClient,
    service: ProcessingService,
    fixtures: Path,
    name: str,
    knowledge_base: uuid.UUID,
) -> tuple[uuid.UUID, uuid.UUID]:
    document_id, version_id = upload(app, client, fixtures, name, knowledge_base)
    process(service, version_id)
    for step in (JobStep.CHUNK, JobStep.EMBED, JobStep.INDEX):
        service.run_step(version_id, step)
    return document_id, version_id


def test_only_active_indexed_versions_are_retrievable(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service: ProcessingService,
    retrieval: RetrievalService,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = _kb_id(app, "ActiveKB", KBAccessLevel.PRIVATE)
    document_id, version_id = _index_document(
        app, client, service, fixtures, "dup-base.pdf", knowledge_base
    )

    results = retrieval.retrieve("immutably", AccessContext(admin_user))
    assert results
    assert any(
        item.document_id == document_id and item.version_id == version_id for item in results
    )

    with app.state.session_factory() as session:
        session.execute(
            update(Document).where(Document.id == document_id).values(active_version_id=None)
        )
        session.commit()
    assert retrieval.retrieve("immutably", AccessContext(admin_user)) == ()

    with app.state.session_factory() as session:
        session.execute(
            update(Document).where(Document.id == document_id).values(active_version_id=version_id)
        )
        session.execute(
            update(DocumentVersion)
            .where(DocumentVersion.id == version_id)
            .values(status=DocumentStatus.EMBEDDING)
        )
        session.commit()
    assert retrieval.retrieve("immutably", AccessContext(admin_user)) == ()


def test_active_indexed_version_survives_newer_review_state(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service: ProcessingService,
    retrieval: RetrievalService,
    fixtures: Path,
) -> None:
    """A newer version in review must not hide content that is already indexed."""
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = _kb_id(app, "ReviewStateKB", KBAccessLevel.PRIVATE)
    document_id, version_id = _index_document(
        app, client, service, fixtures, "dup-base.pdf", knowledge_base
    )

    with app.state.session_factory() as session:
        session.execute(
            update(Document)
            .where(Document.id == document_id)
            .values(status=DocumentStatus.REVIEW_REQUIRED)
        )
        session.commit()

    results = retrieval.retrieve("immutably", AccessContext(admin_user))
    assert any(
        item.document_id == document_id and item.version_id == version_id for item in results
    )

    with app.state.session_factory() as session:
        session.execute(
            update(DocumentVersion)
            .where(DocumentVersion.id == version_id)
            .values(status=DocumentStatus.REVIEW_REQUIRED)
        )
        session.commit()
    assert retrieval.retrieve("immutably", AccessContext(admin_user)) == ()


def test_archived_document_is_not_retrievable_until_restored(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service: ProcessingService,
    retrieval: RetrievalService,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = _kb_id(app, "ArchiveKB", KBAccessLevel.PRIVATE)
    document_id, _ = _index_document(app, client, service, fixtures, "dup-base.pdf", knowledge_base)

    assert any(
        item.document_id == document_id
        for item in retrieval.retrieve("immutably", AccessContext(admin_user))
    )

    archived = client.delete(f"/api/v1/documents/{document_id}")
    assert archived.status_code == 200, archived.text
    assert retrieval.retrieve("immutably", AccessContext(admin_user)) == ()

    restored = client.post(f"/api/v1/documents/{document_id}/restore")
    assert restored.status_code == 200, restored.text
    assert any(
        item.document_id == document_id
        for item in retrieval.retrieve("immutably", AccessContext(admin_user))
    )


def test_private_kb_is_excluded_from_regular_user_retrieval(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    regular_user: User,
    sign_in,
    service: ProcessingService,
    retrieval: RetrievalService,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    private_kb = _kb_id(app, "PrivateKB", KBAccessLevel.PRIVATE)
    public_kb = _kb_id(app, "PublicKB", KBAccessLevel.PUBLIC)
    private_doc, _ = _index_document(app, client, service, fixtures, "dup-base.pdf", private_kb)
    public_doc, _ = _index_document(app, client, service, fixtures, "dup-base.pdf", public_kb)

    regular = retrieval.retrieve("immutably", AccessContext(regular_user))
    assert regular
    assert {item.document_id for item in regular} == {public_doc}
    admin = retrieval.retrieve("immutably", AccessContext(admin_user))
    assert {private_doc, public_doc} <= {item.document_id for item in admin}


def test_kb_document_filters_and_no_evidence(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    regular_user: User,
    sign_in,
    service: ProcessingService,
    retrieval: RetrievalService,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    public_kb = _kb_id(app, "TopicKB", KBAccessLevel.PUBLIC)
    authenticated_kb = _kb_id(app, "PolicyKB", KBAccessLevel.AUTHENTICATED)
    topic_doc, _ = _index_document(app, client, service, fixtures, "dup-topic.pdf", public_kb)
    policy_doc, _ = _index_document(
        app, client, service, fixtures, "dup-base.pdf", authenticated_kb
    )

    regular = retrieval.retrieve("immutably", AccessContext(regular_user))
    assert {item.document_id for item in regular} == {policy_doc}
    assert retrieval.retrieve("immutably", AccessContext(regular_user), kb_id=public_kb) == ()
    assert retrieval.retrieve("immutably", AccessContext(admin_user), document_id=topic_doc) == ()

    filtered = retrieval.retrieve("immutably", AccessContext(admin_user), document_id=policy_doc)
    assert filtered and {item.document_id for item in filtered} == {policy_doc}
