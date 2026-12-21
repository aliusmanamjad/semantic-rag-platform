"""Admin LLM registry: endpoint CRUD, assignments and resolution precedence."""

from __future__ import annotations

import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.db.models.auth import User
from app.db.models.catalog import KnowledgeBase
from app.services.llm_registry import resolve_model


def _kb(app: FastAPI, name: str) -> uuid.UUID:
    with app.state.session_factory() as session:
        record = KnowledgeBase(name=name)
        session.add(record)
        session.commit()
        session.refresh(record)
        return record.id


def test_llm_registry_is_admin_only(
    api: tuple[FastAPI, TestClient], regular_user: User, sign_in
) -> None:
    _app, client = api
    assert client.get("/api/v1/llm-models").status_code == 401
    sign_in(regular_user.email)
    assert client.get("/api/v1/llm-models").status_code == 403
    assert client.get("/api/v1/llm-assignments").status_code == 403
    assert (
        client.post(
            "/api/v1/llm-models", json={"label": "x", "kind": "local", "model": "m"}
        ).status_code
        == 403
    )


def test_llm_models_crud_never_returns_the_api_key(
    api: tuple[FastAPI, TestClient], admin_user: User, sign_in
) -> None:
    _app, client = api
    sign_in(admin_user.email)
    local = client.post(
        "/api/v1/llm-models",
        json={"label": "Local qwen", "kind": "local", "model": "qwen3.5:9b-q4_k_m"},
    )
    assert local.status_code == 201, local.text
    body = local.json()
    assert body["base_url"] == "http://localhost:11434/v1"
    assert body["has_api_key"] is False
    assert "api_key" not in body

    cloud = client.post(
        "/api/v1/llm-models",
        json={
            "label": "Cloud endpoint",
            "kind": "cloud",
            "model": "openai/gpt-oss-20b",
            "base_url": "https://api.groq.com/openai/v1",
            "api_key": "super-secret-key",
        },
    )
    assert cloud.status_code == 201, cloud.text
    assert cloud.json()["has_api_key"] is True
    assert "super-secret-key" not in str(client.get("/api/v1/llm-models").json())

    assert (
        client.post(
            "/api/v1/llm-models", json={"label": "No url", "kind": "cloud", "model": "x"}
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/v1/llm-models", json={"label": "Local qwen", "kind": "local", "model": "x"}
        ).status_code
        == 400
    )

    patched = client.patch(
        f"/api/v1/llm-models/{body['id']}", json={"model": "qwen3.5:9b-q4_k_m-v2"}
    )
    assert patched.status_code == 200
    assert patched.json()["model"] == "qwen3.5:9b-q4_k_m-v2"
    assert client.delete(f"/api/v1/llm-models/{body['id']}").status_code == 204
    assert client.patch(f"/api/v1/llm-models/{body['id']}", json={"label": "x"}).status_code == 404


def test_assignments_upsert_and_resolve_by_role_and_kb(
    api: tuple[FastAPI, TestClient], admin_user: User, sign_in
) -> None:
    app, client = api
    kb = _kb(app, "Assigned KB")
    other = _kb(app, "Other KB")
    sign_in(admin_user.email)
    role_model = client.post(
        "/api/v1/llm-models", json={"label": "Role model", "kind": "local", "model": "m-role"}
    ).json()
    kb_model = client.post(
        "/api/v1/llm-models", json={"label": "KB model", "kind": "local", "model": "m-kb"}
    ).json()

    default = client.put(
        "/api/v1/llm-assignments", json={"llm_model_id": role_model["id"], "role": "user"}
    )
    assert default.status_code == 200, default.text
    exact = client.put(
        "/api/v1/llm-assignments",
        json={"llm_model_id": kb_model["id"], "role": "user", "kb_id": str(kb)},
    )
    assert exact.status_code == 200, exact.text
    again = client.put(
        "/api/v1/llm-assignments",
        json={"llm_model_id": kb_model["id"], "role": "user", "kb_id": str(kb)},
    )
    assert again.json()["id"] == exact.json()["id"]
    assert len(client.get("/api/v1/llm-assignments").json()) == 2

    assert (
        client.put(
            "/api/v1/llm-assignments", json={"llm_model_id": str(uuid.uuid4()), "role": "user"}
        ).status_code
        == 400
    )
    assert (
        client.put(
            "/api/v1/llm-assignments",
            json={"llm_model_id": role_model["id"], "role": "user", "kb_id": str(uuid.uuid4())},
        ).status_code
        == 400
    )

    with app.state.session_factory() as session:
        assert resolve_model(session, "user", {kb}).label == "KB model"
        assert resolve_model(session, "user", {other}).label == "Role model"
        assert resolve_model(session, "user", set()).label == "Role model"
        assert resolve_model(session, "public", {kb}) is None

    # A KB can serve several models at once; assigning activates the new one.
    third = client.post(
        "/api/v1/llm-models", json={"label": "Third model", "kind": "local", "model": "m-third"}
    ).json()
    extra = client.put(
        "/api/v1/llm-assignments",
        json={"llm_model_id": third["id"], "role": "user", "kb_id": str(kb)},
    )
    assert extra.status_code == 200, extra.text
    listed = client.get("/api/v1/llm-assignments").json()
    assert len(listed) == 3
    active = {item["id"]: item["is_active"] for item in listed}
    assert active[extra.json()["id"]] is True
    assert active[exact.json()["id"]] is False
    assert active[default.json()["id"]] is True
    with app.state.session_factory() as session:
        assert resolve_model(session, "user", {kb}).label == "Third model"

    # The status is editable: activating one shadows the rest of its group.
    toggled = client.patch(
        f"/api/v1/llm-assignments/{exact.json()['id']}", json={"is_active": True}
    )
    assert toggled.status_code == 200, toggled.text
    assert toggled.json()["is_active"] is True
    listed = {item["id"]: item for item in client.get("/api/v1/llm-assignments").json()}
    assert listed[extra.json()["id"]]["is_active"] is False
    with app.state.session_factory() as session:
        assert resolve_model(session, "user", {kb}).label == "KB model"

    # Deactivating everything in a group falls back to the role default.
    assert (
        client.patch(
            f"/api/v1/llm-assignments/{exact.json()['id']}", json={"is_active": False}
        ).status_code
        == 200
    )
    with app.state.session_factory() as session:
        assert resolve_model(session, "user", {kb}).label == "Role model"

    assert client.delete(f"/api/v1/llm-assignments/{exact.json()['id']}").status_code == 204
    assert client.delete(f"/api/v1/llm-assignments/{extra.json()['id']}").status_code == 204
    with app.state.session_factory() as session:
        assert resolve_model(session, "user", {kb}).label == "Role model"
