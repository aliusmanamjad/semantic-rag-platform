"""UAT feedback capture from signed-in and public users, listed for admins."""

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.db.models.auth import User


def _payload(verdict: str = "approved") -> dict[str, object]:
    return {
        "message_ref": "msg-1",
        "question": "What are the One Window timings?",
        "answer": "9:00 to 18:00 [1].",
        "verdict": verdict,
        "comment": "Answer looked right.",
    }


def test_feedback_requires_a_session(api: tuple[FastAPI, TestClient]) -> None:
    _app, client = api
    assert client.post("/api/v1/feedback", json=_payload()).status_code == 401
    assert client.post("/api/v1/public/feedback", json=_payload()).status_code == 401


def test_signed_in_and_public_users_can_record_feedback(
    api: tuple[FastAPI, TestClient], regular_user: User, sign_in
) -> None:
    app, client = api
    sign_in(regular_user.email)
    created = client.post("/api/v1/feedback", json=_payload("disapproved"))
    assert created.status_code == 201, created.text
    assert created.json()["verdict"] == "disapproved"
    assert created.json()["actor_user_id"] == str(regular_user.id)
    assert created.json()["comment"] == "Answer looked right."

    client.cookies.clear()
    app.state.settings.public_chat_enabled = True
    assert client.post("/api/v1/public/sessions").status_code == 201
    public = client.post("/api/v1/public/feedback", json=_payload())
    assert public.status_code == 201, public.text
    assert public.json()["public_session_id"] is not None


def test_only_admins_list_feedback(
    api: tuple[FastAPI, TestClient], admin_user: User, regular_user: User, sign_in
) -> None:
    _app, client = api
    sign_in(admin_user.email)
    assert client.post("/api/v1/feedback", json=_payload()).status_code == 201

    sign_in(regular_user.email)
    assert client.get("/api/v1/feedback").status_code == 403

    sign_in(admin_user.email)
    listed = client.get("/api/v1/feedback")
    assert listed.status_code == 200
    body = listed.json()
    assert body["total"] == 1
    assert body["items"][0]["question"] == "What are the One Window timings?"


def test_invalid_verdict_is_rejected(
    api: tuple[FastAPI, TestClient], regular_user: User, sign_in
) -> None:
    _app, client = api
    sign_in(regular_user.email)
    response = client.post("/api/v1/feedback", json=_payload("maybe"))
    assert response.status_code in (400, 422)
