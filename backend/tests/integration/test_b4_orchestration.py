"""B4 integration tests: L1/L2/L3 candidate creation and KB isolation."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.db.enums import DocumentStatus, DuplicateLevel, JobStep
from app.db.models.auth import User
from app.services.processing import ProcessingService
from rag.dedupe import content_fingerprint
from rag.extraction import PyMuPdfExtractor
from tests.conftest import RecordingQueue
from tests.fixtures.generate import generate_all
from tests.integration.b4_support import (
    candidates,
    canonical_text,
    kb_id,
    process,
    sha,
    status,
    upload,
)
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


def test_identical_file_produces_l1_candidate(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service: ProcessingService,
    processing_queue: RecordingQueue,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = kb_id(app, "ExactKB")
    _, first = upload(app, client, fixtures, "dup-base.pdf", knowledge_base)
    process(service, first)
    assert (str(first), JobStep.DEDUPE.value) in processing_queue.calls
    assert processing_queue.calls[-1] == (str(first), JobStep.CHUNK.value)
    _, second = upload(app, client, fixtures, "dup-base.pdf", knowledge_base)
    process(service, second)

    assert status(app, first)[0] is DocumentStatus.APPROVED
    assert status(app, second)[0] is DocumentStatus.REVIEW_REQUIRED
    found = candidates(app, second)
    assert len(found) == 1
    assert found[0].level is DuplicateLevel.L1_EXACT
    assert found[0].score == 1.0
    assert found[0].matched_version_id == first
    assert status(app, second)[2] == content_fingerprint(canonical_text(app, second))


def test_renamed_bytes_produce_l2_candidate(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service: ProcessingService,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = kb_id(app, "RenamedKB")
    _, first = upload(app, client, fixtures, "dup-base.pdf", knowledge_base)
    _, renamed = upload(app, client, fixtures, "dup-renamed.pdf", knowledge_base)
    assert sha(app, first) != sha(app, renamed)

    process(service, first)
    process(service, renamed)

    found = candidates(app, renamed)
    assert len(found) == 1
    assert found[0].level is DuplicateLevel.L2_CONTENT
    assert found[0].matched_version_id == first
    assert status(app, renamed)[0] is DocumentStatus.REVIEW_REQUIRED


def test_near_duplicate_produces_l3_candidate(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service: ProcessingService,
    test_settings: Settings,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = kb_id(app, "NearKB")
    _, first = upload(app, client, fixtures, "dup-base.pdf", knowledge_base)
    _, near = upload(app, client, fixtures, "dup-near.pdf", knowledge_base)

    process(service, first)
    process(service, near)

    found = candidates(app, near)
    assert found
    assert all(item.level is DuplicateLevel.L3_NEAR for item in found)
    assert max(item.score for item in found) >= test_settings.near_dup_jaccard_threshold
    assert status(app, near)[0] is DocumentStatus.REVIEW_REQUIRED


def test_same_topic_different_document_is_approved(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service: ProcessingService,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    knowledge_base = kb_id(app, "TopicKB")
    _, first = upload(app, client, fixtures, "dup-base.pdf", knowledge_base)
    _, topic = upload(app, client, fixtures, "dup-topic.pdf", knowledge_base)

    process(service, first)
    process(service, topic)

    assert candidates(app, topic) == []
    assert status(app, topic)[:2] == (DocumentStatus.APPROVED, DocumentStatus.APPROVED)


def test_candidates_are_scoped_to_one_knowledge_base(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
    service: ProcessingService,
    fixtures: Path,
) -> None:
    app, client = api
    sign_in(admin_user.email)
    first_kb = kb_id(app, "ScopedOne")
    second_kb = kb_id(app, "ScopedTwo")
    _, first = upload(app, client, fixtures, "dup-base.pdf", first_kb)
    _, other = upload(app, client, fixtures, "dup-base.pdf", second_kb)

    process(service, first)
    process(service, other)

    assert candidates(app, other) == []
    assert status(app, other)[0] is DocumentStatus.APPROVED
