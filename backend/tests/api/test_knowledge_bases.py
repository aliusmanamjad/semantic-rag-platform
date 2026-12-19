from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.enums import KBAccessLevel
from app.db.models.auth import User
from app.db.models.catalog import KnowledgeBase


def test_kb_crud_requires_admin(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    regular_user: User,
    sign_in,
) -> None:
    _app, client = api
    payload = {"name": "Policies", "description": "Internal", "access_level": "authenticated"}
    assert client.post("/api/v1/knowledge-bases", json=payload).status_code == 401

    sign_in(regular_user.email)
    assert client.post("/api/v1/knowledge-bases", json=payload).status_code == 403

    sign_in(admin_user.email)
    created = client.post("/api/v1/knowledge-bases", json=payload)
    assert created.status_code == 201
    kb_id = created.json()["id"]
    assert created.json()["document_count"] == 0

    updated = client.patch(
        f"/api/v1/knowledge-bases/{kb_id}",
        json={"name": "Policies v2", "description": None, "access_level": "private"},
    )
    assert updated.status_code == 200
    assert updated.json()["name"] == "Policies v2"
    assert updated.json()["access_level"] == "private"

    assert client.delete(f"/api/v1/knowledge-bases/{kb_id}").status_code == 204
    assert client.get(f"/api/v1/knowledge-bases/{kb_id}").status_code == 404


def test_kb_visibility_is_filtered_in_sql(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    regular_user: User,
    sign_in,
) -> None:
    app, client = api
    with app.state.session_factory() as session:
        session.add_all(
            [
                KnowledgeBase(name="Private", access_level=KBAccessLevel.PRIVATE),
                KnowledgeBase(name="Shared", access_level=KBAccessLevel.AUTHENTICATED),
                KnowledgeBase(name="Open", access_level=KBAccessLevel.PUBLIC),
            ]
        )
        session.commit()
        shared_id = session.scalar(
            select(KnowledgeBase.id).where(KnowledgeBase.name == "Shared")
        )

    assert client.get("/api/v1/knowledge-bases").status_code == 401
    sign_in(regular_user.email)
    visible = client.get("/api/v1/knowledge-bases")
    assert visible.status_code == 200
    assert {item["name"] for item in visible.json()} == {"Open"}

    sign_in(admin_user.email)
    granted = client.put(
        f"/api/v1/users/{regular_user.id}/kb-access", json={"kb_ids": [str(shared_id)]}
    )
    assert granted.status_code == 200, granted.text

    sign_in(regular_user.email)
    after_grant = client.get("/api/v1/knowledge-bases")
    assert {item["name"] for item in after_grant.json()} == {"Shared", "Open"}

    sign_in(admin_user.email)
    all_items = client.get("/api/v1/knowledge-bases")
    assert {item["name"] for item in all_items.json()} == {"Private", "Shared", "Open"}
