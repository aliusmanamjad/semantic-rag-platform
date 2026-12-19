"""Per-user knowledge-base grants and the resulting visibility."""

from __future__ import annotations

import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.db.enums import KBAccessLevel
from app.db.models.auth import User
from app.db.models.catalog import KnowledgeBase


def _kb(app: FastAPI, name: str, level: KBAccessLevel = KBAccessLevel.PRIVATE) -> uuid.UUID:
    with app.state.session_factory() as session:
        record = KnowledgeBase(name=name, access_level=level)
        session.add(record)
        session.commit()
        session.refresh(record)
        return record.id


def test_kb_access_is_admin_only_and_replaces_grants(
    api: tuple[FastAPI, TestClient], admin_user: User, regular_user: User, sign_in
) -> None:
    app, client = api
    first = _kb(app, "Alpha")
    second = _kb(app, "Beta")
    path = f"/api/v1/users/{regular_user.id}/kb-access"

    assert client.get(path).status_code == 401
    sign_in(regular_user.email)
    assert client.get(path).status_code == 403
    assert client.put(path, json={"kb_ids": [str(first)]}).status_code == 403

    sign_in(admin_user.email)
    assert client.get(path).json() == {"user_id": str(regular_user.id), "kb_ids": []}
    granted = client.put(path, json={"kb_ids": [str(first), str(second)]})
    assert granted.status_code == 200, granted.text
    assert set(granted.json()["kb_ids"]) == {str(first), str(second)}
    replaced = client.put(path, json={"kb_ids": [str(second)]})
    assert replaced.json()["kb_ids"] == [str(second)]
    assert client.put(path, json={"kb_ids": [str(uuid.uuid4())]}).status_code == 400
    assert client.get(f"/api/v1/users/{uuid.uuid4()}/kb-access").status_code == 404


def test_regular_user_sees_only_granted_and_public_knowledge_bases(
    api: tuple[FastAPI, TestClient], admin_user: User, regular_user: User, sign_in
) -> None:
    app, client = api
    granted = _kb(app, "Granted", KBAccessLevel.AUTHENTICATED)
    _kb(app, "Hidden", KBAccessLevel.AUTHENTICATED)
    _kb(app, "Open", KBAccessLevel.PUBLIC)

    sign_in(admin_user.email)
    response = client.put(
        f"/api/v1/users/{regular_user.id}/kb-access", json={"kb_ids": [str(granted)]}
    )
    assert response.status_code == 200, response.text

    sign_in(regular_user.email)
    visible = client.get("/api/v1/knowledge-bases")
    assert visible.status_code == 200, visible.text
    names = {item["name"] for item in visible.json()}
    assert names == {"Granted", "Open"}
