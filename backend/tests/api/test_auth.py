from __future__ import annotations

import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.core.security import hash_token
from app.db.models.audit import AuditLog
from app.db.models.auth import RefreshToken, User
from app.main import create_app


def test_register_authenticates_and_me(api: tuple[FastAPI, TestClient]) -> None:
    _app, client = api
    response = client.post(
        "/api/v1/auth/register",
        json={"email": "new.user@example.com", "password": "LongPassphrase123!"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body["role"] == "user"
    assert "password" not in body
    me = client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["id"] == body["id"]


def test_security_headers_are_sent_on_every_response(
    api: tuple[FastAPI, TestClient],
) -> None:
    _app, client = api
    response = client.get("/health")
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'none'" in response.headers["Content-Security-Policy"]
    assert "Strict-Transport-Security" not in response.headers


def test_me_requires_authentication(api: tuple[FastAPI, TestClient]) -> None:
    _app, client = api
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_login_failure_is_generic(api: tuple[FastAPI, TestClient]) -> None:
    _app, client = api
    client.post(
        "/api/v1/auth/register",
        json={"email": "login@example.com", "password": "LongPassphrase123!"},
    )
    client.cookies.clear()
    response = client.post(
        "/api/v1/auth/login",
        json={"email": "login@example.com", "password": "WrongPassphrase123!"},
    )
    assert response.status_code == 401
    assert response.json() == {
        "error": {
            "code": "UNAUTHORIZED",
            "message": "Authentication is required.",
            "request_id": response.json()["error"]["request_id"],
        }
    }


def test_refresh_requires_cookie(api: tuple[FastAPI, TestClient]) -> None:
    _app, client = api
    response = client.post("/api/v1/auth/refresh")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_refresh_rotates_tokens_in_one_family(
    api: tuple[FastAPI, TestClient], regular_user: User, sign_in
) -> None:
    app, client = api
    sign_in(regular_user.email)
    old_refresh = client.cookies.get("refresh")
    old_access = client.cookies.get("access")
    assert old_refresh is not None and old_access is not None

    response = client.post("/api/v1/auth/refresh")
    assert response.status_code == 200
    assert response.json()["id"] == str(regular_user.id)
    new_refresh = client.cookies.get("refresh")
    new_access = client.cookies.get("access")
    assert new_refresh is not None and new_access is not None
    assert new_refresh != old_refresh
    assert new_access
    assert client.get("/api/v1/auth/me").status_code == 200

    with app.state.session_factory() as session:
        tokens = session.scalars(
            select(RefreshToken).where(RefreshToken.user_id == regular_user.id)
        ).all()
        assert len(tokens) == 2
        assert len({token.family_id for token in tokens}) == 1
        old = next(token for token in tokens if token.token_hash == hash_token(old_refresh))
        new = next(token for token in tokens if token.token_hash == hash_token(new_refresh))
        assert old.revoked_at is not None
        assert new.revoked_at is None


def test_refresh_reuse_revokes_entire_family(
    api: tuple[FastAPI, TestClient], regular_user: User, sign_in
) -> None:
    app, client = api
    sign_in(regular_user.email)
    original = client.cookies.get("refresh")
    assert original is not None
    assert client.post("/api/v1/auth/refresh").status_code == 200
    rotated = client.cookies.get("refresh")
    assert rotated is not None and rotated != original

    client.cookies.set("refresh", original)
    reuse = client.post("/api/v1/auth/refresh")
    assert reuse.status_code == 401
    assert reuse.json()["error"]["code"] == "UNAUTHORIZED"

    with app.state.session_factory() as session:
        tokens = session.scalars(
            select(RefreshToken).where(RefreshToken.user_id == regular_user.id)
        ).all()
        assert tokens
        assert all(token.revoked_at is not None for token in tokens)
        assert (
            session.scalar(select(AuditLog).where(AuditLog.action == "REFRESH_REUSE_DETECTED"))
            is not None
        )

    client.cookies.set("refresh", rotated)
    assert client.post("/api/v1/auth/refresh").status_code == 401


def test_cross_origin_refresh_is_rejected(
    api: tuple[FastAPI, TestClient], regular_user: User, sign_in
) -> None:
    _app, client = api
    sign_in(regular_user.email)
    response = client.post("/api/v1/auth/refresh", headers={"Origin": "https://evil.example"})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_refresh_is_rate_limited(
    api: tuple[FastAPI, TestClient], test_settings: Settings, regular_user: User, sign_in
) -> None:
    _app, client = api
    sign_in(regular_user.email)
    cookies = dict(client.cookies)
    limited = test_settings.model_copy(update={"auth_rate_limit": "1/minute"})
    peer = f"203.0.113.{uuid.uuid4().int % 200 + 1}"
    with TestClient(
        create_app(limited), client=(peer, 50000), headers={"Origin": "http://testserver"}
    ) as limited_client:
        limited_client.cookies.update(cookies)
        assert limited_client.post("/api/v1/auth/refresh").status_code == 200
        second = limited_client.post("/api/v1/auth/refresh")
        assert second.status_code == 429
        assert second.json()["error"]["code"] == "RATE_LIMITED"


def test_logout_revokes_refresh_family(
    api: tuple[FastAPI, TestClient], regular_user: User, sign_in
) -> None:
    app, client = api
    sign_in(regular_user.email)
    logout = client.post("/api/v1/auth/logout")
    assert logout.status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401
    with app.state.session_factory() as session:
        tokens = session.scalars(select(RefreshToken)).all()
        assert tokens
        assert all(token.revoked_at is not None for token in tokens)


def test_duplicate_registration_does_not_reveal_account(
    api: tuple[FastAPI, TestClient], regular_user: User
) -> None:
    _app, client = api
    response = client.post(
        "/api/v1/auth/register",
        json={"email": regular_user.email.upper(), "password": "AnotherPassphrase123!"},
    )
    assert response.status_code == 400
    assert response.json()["error"]["code"] == "VALIDATION_ERROR"


def test_cross_origin_unsafe_request_is_rejected(
    api: tuple[FastAPI, TestClient], regular_user: User, sign_in
) -> None:
    _app, client = api
    sign_in(regular_user.email)
    response = client.post("/api/v1/auth/logout", headers={"Origin": "https://evil.example"})
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_cookie_authenticated_request_without_origin_is_rejected(
    api: tuple[FastAPI, TestClient], regular_user: User, sign_in
) -> None:
    _app, client = api
    sign_in(regular_user.email)
    client.headers.pop("origin", None)

    response = client.post("/api/v1/auth/logout")

    assert response.status_code == 403
    assert response.json()["error"]["code"] == "FORBIDDEN"


def test_auth_routes_are_rate_limited(
    api: tuple[FastAPI, TestClient], test_settings: Settings, regular_user: User
) -> None:
    _app, client = api
    limited = test_settings.model_copy(update={"auth_rate_limit": "1/minute"})
    peer = f"203.0.113.{uuid.uuid4().int % 200 + 1}"
    with TestClient(
        create_app(limited), client=(peer, 50000), headers={"Origin": "http://testserver"}
    ) as limited_client:
        payload = {"email": regular_user.email, "password": "TestPassphrase123!"}
        first = limited_client.post("/api/v1/auth/login", json=payload)
        assert first.status_code == 200
        second = limited_client.post("/api/v1/auth/login", json=payload)
        assert second.status_code == 429
        assert second.json()["error"]["code"] == "RATE_LIMITED"
