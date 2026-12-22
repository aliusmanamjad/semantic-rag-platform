from __future__ import annotations

import uuid
from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import text

from app.core.config import Settings
from app.core.security import PasswordManager
from app.db.base import Base
from app.db.enums import UserRole
from app.db.models import auth as auth_models  # noqa: F401 - register tables
from app.db.models import catalog as catalog_models  # noqa: F401
from app.db.models import chat as chat_models  # noqa: F401
from app.db.models import config as config_models  # noqa: F401 - register tables
from app.db.models import rag as rag_models  # noqa: F401
from app.db.models.auth import User
from app.main import create_app
from rag.domain.enums import JobStep
from rag.ports import EmbeddingProvider, LlmProvider
from tests.b6_support import FakeEmbeddingProvider
from tests.b7_support import FakeLlmProvider
from tests.db_safety import require_disposable_database

TEST_PASSWORD = "TestPassphrase123!"
# Browsers send Origin on every unsafe request; cookie-authenticated requests
# without it are rejected, so the shared client behaves like a browser.
TEST_ORIGIN = "http://testserver"


class RecordingQueue:
    """In-memory queue used by tests; never contacts the broker."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def enqueue(self, version_id: uuid.UUID, step: JobStep) -> None:
        self.calls.append((str(version_id), step.value))


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    data = tmp_path / "data"
    return Settings(
        app_env="development",
        log_level="WARNING",
        llm_base_url="http://llm.invalid/v1",
        rag_followup_rewrite_enabled=False,
        cors_origins="",
        trust_proxy_headers=False,
        public_chat_enabled=False,
        public_chat_kb_ids="",
        rerank_enabled=False,
        semantic_cache_enabled=False,
        rag_critique_enabled=False,
        retrieval_top_k=5,
        auth_rate_limit="1000/minute",
        documents_dir=data / "documents",
        inbox_dir=data / "documents/inbox",
        lda_documents_dir=data / "LDA_documents",
        processing_dir=data / "documents/processing",
        processed_dir=data / "documents/processed",
        rejected_dir=data / "documents/rejected",
        failed_dir=data / "documents/failed",
        extracted_dir=data / "extracted",
        ocr_dir=data / "ocr",
    )


@pytest.fixture
def processing_queue() -> RecordingQueue:
    return RecordingQueue()


@pytest.fixture
def llm_provider() -> LlmProvider:
    return FakeLlmProvider(["No grounded answer available."])


@pytest.fixture
def embedding_provider(test_settings: Settings) -> EmbeddingProvider:
    return FakeEmbeddingProvider(test_settings.embedding_model, test_settings.embedding_dim)


@pytest.fixture
def api(
    test_settings: Settings,
    processing_queue: RecordingQueue,
    llm_provider: LlmProvider,
    embedding_provider: EmbeddingProvider,
) -> Iterator[tuple[FastAPI, TestClient]]:
    require_disposable_database(test_settings.postgres_db)
    app = create_app(
        test_settings,
        processing_queue=processing_queue,
        embedding_provider=embedding_provider,
        llm_provider=llm_provider,
    )
    with TestClient(app, headers={"Origin": TEST_ORIGIN}) as client:
        _truncate(app)
        processing_queue.calls.clear()
        yield app, client
        _truncate(app)


@pytest.fixture
def admin_user(api: tuple[FastAPI, TestClient], test_settings: Settings) -> User:
    return _create_user(api[0], "admin@example.com", UserRole.ADMIN, test_settings)


@pytest.fixture
def reviewer_user(api: tuple[FastAPI, TestClient], test_settings: Settings) -> User:
    return _create_user(api[0], "reviewer@example.com", UserRole.REVIEWER, test_settings)


@pytest.fixture
def regular_user(api: tuple[FastAPI, TestClient], test_settings: Settings) -> User:
    return _create_user(api[0], "user@example.com", UserRole.USER, test_settings)


@pytest.fixture
def sign_in(api: tuple[FastAPI, TestClient]) -> Callable[[str], None]:
    def login(email: str) -> None:
        client = api[1]
        client.cookies.clear()
        response = client.post(
            "/api/v1/auth/login", json={"email": email, "password": TEST_PASSWORD}
        )
        assert response.status_code == 200, response.text

    return login


def _create_user(app: FastAPI, email: str, role: UserRole, settings: Settings) -> User:
    factory = app.state.session_factory
    with factory() as session:
        user = User(
            email=email,
            password_hash=PasswordManager(settings).hash(TEST_PASSWORD),
            role=role,
            is_active=True,
        )
        session.add(user)
        session.commit()
        session.refresh(user)
        return user


def _truncate(app: FastAPI) -> None:
    require_disposable_database(app.state.settings.postgres_db)
    factory = app.state.session_factory
    tables = ", ".join(f'"{table.name}"' for table in Base.metadata.sorted_tables)
    with factory() as session:
        session.execute(text(f"TRUNCATE TABLE {tables} RESTART IDENTITY CASCADE"))
        session.commit()
