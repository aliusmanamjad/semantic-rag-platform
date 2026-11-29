from __future__ import annotations

from collections.abc import Callable, Iterator

import httpx
import pytest
from redis import Redis

from app.core.config import Settings
from app.db.session import create_db_engine, create_session_factory
from app.services.ops import ReadinessService

pytestmark = pytest.mark.integration

Handler = Callable[[httpx.Request], httpx.Response]


@pytest.fixture
def make_service(test_settings: Settings) -> Iterator[Callable[[Handler], ReadinessService]]:
    engine = create_db_engine(test_settings)
    session_factory = create_session_factory(engine)
    redis_client = Redis.from_url(test_settings.redis_url, decode_responses=False)
    clients: list[httpx.Client] = []

    def build(handler: Handler) -> ReadinessService:
        client = httpx.Client(transport=httpx.MockTransport(handler))
        clients.append(client)
        return ReadinessService(
            settings=test_settings,
            session_factory=session_factory,
            redis_client=redis_client,
            http_client=client,
        )

    try:
        yield build
    finally:
        for client in clients:
            client.close()
        redis_client.close()
        engine.dispose()


def ok_handler(_request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"data": []})


def test_all_dependencies_ready(make_service: Callable[[Handler], ReadinessService]) -> None:
    result = make_service(ok_handler).check()
    assert result.status == "ready"
    assert all(value == "ok" for value in result.checks.values())
    assert set(result.checks) == {"database", "redis", "embedding_dimension", "llm"}


def test_llm_error_status_marks_unavailable(
    make_service: Callable[[Handler], ReadinessService],
) -> None:
    def failing(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(503)

    result = make_service(failing).check()
    assert result.status == "unavailable"
    assert result.checks["llm"] == "unavailable"
    assert result.checks["database"] == "ok"


def test_llm_network_error_marks_unavailable(
    make_service: Callable[[Handler], ReadinessService],
) -> None:
    def unreachable(_request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("unreachable")

    result = make_service(unreachable).check()
    assert result.status == "unavailable"
    assert result.checks["llm"] == "unavailable"
