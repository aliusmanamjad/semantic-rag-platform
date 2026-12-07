"""Origin handling for the same-origin Next.js rewrite used by live chat."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app
from rag.ports import EmbeddingProvider, LlmProvider, ProcessingQueue
from tests.conftest import _truncate

pytestmark = pytest.mark.api

ProxyApp = Callable[..., AbstractContextManager[tuple[FastAPI, TestClient]]]


@pytest.fixture
def proxy_app(
    test_settings: Settings,
    processing_queue: ProcessingQueue,
    llm_provider: LlmProvider,
    embedding_provider: EmbeddingProvider,
) -> ProxyApp:
    """Build an app whose direct peer is controllable, like a reverse proxy chain."""

    @contextmanager
    def open_app(
        *,
        trust_proxy_headers: bool,
        trusted_proxy_ips: str = "",
        peer: tuple[str, int] = ("127.0.0.1", 50000),
    ) -> Iterator[tuple[FastAPI, TestClient]]:
        settings = test_settings.model_copy(
            update={
                "trust_proxy_headers": trust_proxy_headers,
                "trusted_proxy_ips": trusted_proxy_ips,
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
        with TestClient(app, client=peer) as client:
            _truncate(app)
            try:
                yield app, client
            finally:
                _truncate(app)

    return open_app


def test_trusted_proxy_forwarded_host_satisfies_origin_guard(proxy_app: ProxyApp) -> None:
    with proxy_app(trust_proxy_headers=True, trusted_proxy_ips="127.0.0.1/32") as (_, client):
        response = client.post(
            "/api/v1/public/sessions",
            headers={
                "Origin": "http://127.0.0.1:3000",
                "X-Forwarded-Host": "127.0.0.1:3000",
            },
        )
        assert response.status_code == 201


def test_trusted_proxy_honours_the_forwarded_scheme(proxy_app: ProxyApp) -> None:
    with proxy_app(trust_proxy_headers=True, trusted_proxy_ips="127.0.0.1/32") as (_, client):
        response = client.post(
            "/api/v1/public/sessions",
            headers={
                "Origin": "https://app.example",
                "X-Forwarded-Host": "app.example",
                "X-Forwarded-Proto": "https",
            },
        )
        assert response.status_code == 201


def test_trusted_proxy_still_rejects_a_different_origin(proxy_app: ProxyApp) -> None:
    with proxy_app(trust_proxy_headers=True, trusted_proxy_ips="127.0.0.1/32") as (_, client):
        response = client.post(
            "/api/v1/public/sessions",
            headers={"Origin": "http://evil.example", "X-Forwarded-Host": "127.0.0.1:3000"},
        )
        assert response.status_code == 403


def test_trusted_proxy_rejects_a_scheme_mismatch(proxy_app: ProxyApp) -> None:
    with proxy_app(trust_proxy_headers=True, trusted_proxy_ips="127.0.0.1/32") as (_, client):
        response = client.post(
            "/api/v1/public/sessions",
            headers={
                "Origin": "https://app.example",
                "X-Forwarded-Host": "app.example",
                "X-Forwarded-Proto": "http",
            },
        )
        assert response.status_code == 403


def test_unlisted_peer_cannot_spoof_forwarded_headers(proxy_app: ProxyApp) -> None:
    with proxy_app(
        trust_proxy_headers=True,
        trusted_proxy_ips="10.0.0.0/8",
        peer=("127.0.0.1", 50000),
    ) as (_, client):
        response = client.post(
            "/api/v1/public/sessions",
            headers={
                "Origin": "http://127.0.0.1:3000",
                "X-Forwarded-Host": "127.0.0.1:3000",
            },
        )
        assert response.status_code == 403


def test_forwarded_headers_are_ignored_by_default(proxy_app: ProxyApp) -> None:
    with proxy_app(trust_proxy_headers=False) as (_, client):
        response = client.post(
            "/api/v1/public/sessions",
            headers={
                "Origin": "http://127.0.0.1:3000",
                "X-Forwarded-Host": "127.0.0.1:3000",
            },
        )
        assert response.status_code == 403
