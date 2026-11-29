"""Origin handling for the same-origin Next.js rewrite used by live chat."""

from __future__ import annotations

from collections.abc import Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from rag.ports import EmbeddingProvider, LlmProvider, ProcessingQueue
from tests.conftest import _truncate

pytestmark = pytest.mark.api


@pytest.fixture
def trusted_proxy_api(
    test_settings: Settings,
    processing_queue: ProcessingQueue,
    llm_provider: LlmProvider,
    embedding_provider: EmbeddingProvider,
) -> Iterator[tuple[FastAPI, TestClient]]:
    settings = test_settings.model_copy(
        update={
            "trust_proxy_headers": True,
            "public_chat_enabled": True,
            "public_rate_limit": "1000/minute",
        }
    )
    app = create_app(
        settings,
        processing_queue=processing_queue,
        embedding_provider=embedding_provider,
        llm_provider=llm_provider,
    )
    with TestClient(app) as client:
        _truncate(app)
        try:
            yield app, client
        finally:
            _truncate(app)


def test_trusted_proxy_forwarded_host_satisfies_origin_guard(
    trusted_proxy_api: tuple[FastAPI, TestClient],
) -> None:
    _, client = trusted_proxy_api

    response = client.post(
        "/api/v1/public/sessions",
        headers={
            "Origin": "http://127.0.0.1:3000",
            "X-Forwarded-Host": "127.0.0.1:3000",
        },
    )

    assert response.status_code == 201


def test_trusted_proxy_still_rejects_a_different_origin(
    trusted_proxy_api: tuple[FastAPI, TestClient],
) -> None:
    _, client = trusted_proxy_api

    response = client.post(
        "/api/v1/public/sessions",
        headers={"Origin": "http://evil.example", "X-Forwarded-Host": "127.0.0.1:3000"},
    )

    assert response.status_code == 403


def test_forwarded_host_is_ignored_by_default(
    api: tuple[FastAPI, TestClient],
) -> None:
    app, client = api
    app.state.settings.public_chat_enabled = True

    response = client.post(
        "/api/v1/public/sessions",
        headers={"Origin": "http://127.0.0.1:3000", "X-Forwarded-Host": "127.0.0.1:3000"},
    )

    assert response.status_code == 403
