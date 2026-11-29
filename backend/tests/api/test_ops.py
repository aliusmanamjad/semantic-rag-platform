from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.deps import readiness_service_dependency
from app.main import create_app
from app.schemas.ops import ReadinessResponse
from rag.domain.errors import NotFoundError

pytestmark = __import__("pytest").mark.api


class StubReadinessService:
    def check(self) -> ReadinessResponse:
        return ReadinessResponse(status="unavailable", checks={"database": "unavailable"})


def test_health_returns_liveness(api: tuple[FastAPI, TestClient]) -> None:
    _app, client = api
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["X-Request-ID"]


def test_ready_uses_the_service_layer(api: tuple[FastAPI, TestClient]) -> None:
    app, client = api
    app.dependency_overrides[readiness_service_dependency] = lambda: StubReadinessService()
    try:
        response = client.get("/ready")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 200
    assert response.json()["status"] == "unavailable"


def test_domain_errors_use_the_contract_shape(test_settings: object) -> None:
    from app.core.config import Settings

    settings = test_settings
    assert isinstance(settings, Settings)
    app = create_app(settings)

    @app.get("/_boom")
    def boom() -> None:
        raise NotFoundError("secret internal detail")

    with TestClient(app) as client:
        response = client.get("/_boom")

    assert response.status_code == 404
    body = response.json()["error"]
    assert body["code"] == "NOT_FOUND"
    assert body["request_id"]
    assert "secret internal detail" not in response.text
