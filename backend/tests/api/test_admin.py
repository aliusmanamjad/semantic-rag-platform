from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.enums import (
    DocumentStatus,
    DuplicateLevel,
    KBAccessLevel,
    MessageRole,
    MessageStatus,
)
from app.db.models.auth import User
from app.db.models.catalog import Document, DocumentVersion, KnowledgeBase
from app.db.models.chat import Conversation, Message
from app.db.models.config import ConfigOverride
from app.db.models.rag import DuplicateCandidate, DuplicateDecision

PDF_PATH = "aa/digest.pdf"


def _candidate(app: FastAPI) -> uuid.UUID:
    with app.state.session_factory() as session:
        kb = KnowledgeBase(name="Dupes", access_level=KBAccessLevel.PRIVATE)
        session.add(kb)
        session.flush()
        versions = []
        for index in range(2):
            document = Document(
                kb_id=kb.id,
                title=f"Doc {index}",
                filename=f"doc-{index}.pdf",
                status=DocumentStatus.DISCOVERED,
            )
            session.add(document)
            session.flush()
            version = DocumentVersion(
                document_id=document.id,
                version_no=1,
                status=DocumentStatus.DISCOVERED,
                sha256=f"digest-{index}",
                file_path=PDF_PATH,
            )
            session.add(version)
            session.flush()
            versions.append(version)
        candidate = DuplicateCandidate(
            source_version_id=versions[0].id,
            matched_version_id=versions[1].id,
            level=DuplicateLevel.L1_EXACT,
            score=1.0,
        )
        session.add(candidate)
        session.commit()
        session.refresh(candidate)
        return candidate.id


def test_duplicate_decision_requires_admin_and_is_append_only(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    regular_user: User,
    sign_in,
) -> None:
    app, client = api
    candidate_id = _candidate(app)
    assert client.get("/api/v1/duplicates").status_code == 401
    sign_in(regular_user.email)
    assert client.get("/api/v1/duplicates").status_code == 403
    assert (
        client.post(
            f"/api/v1/duplicates/{candidate_id}/decision", json={"outcome": "APPROVED"}
        ).status_code
        == 403
    )

    sign_in(admin_user.email)
    listed = client.get("/api/v1/duplicates")
    assert listed.status_code == 200
    assert listed.json()["total"] == 1
    assert listed.json()["items"][0]["source_title"] == "Doc 0"

    decided = client.post(
        f"/api/v1/duplicates/{candidate_id}/decision",
        json={"outcome": "REJECTED", "note": "Reviewed"},
    )
    assert decided.status_code == 200
    assert decided.json()["status"] == "REJECTED"
    again = client.post(f"/api/v1/duplicates/{candidate_id}/decision", json={"outcome": "APPROVED"})
    assert again.status_code == 409
    with app.state.session_factory() as session:
        decisions = session.scalars(select(DuplicateDecision)).all()
        assert len(decisions) == 1
        assert decisions[0].note == "Reviewed"


def test_admin_stats_users_and_audit_logs(
    api: tuple[FastAPI, TestClient], admin_user: User, regular_user: User, sign_in
) -> None:
    app, client = api
    assert client.get("/api/v1/admin/stats").status_code == 401
    sign_in(regular_user.email)
    assert client.get("/api/v1/admin/stats").status_code == 403

    now = datetime.now(UTC)
    with app.state.session_factory() as session:
        recent = Conversation(owner_user_id=admin_user.id, title="Recent chat")
        stale = Conversation(owner_user_id=admin_user.id, title="Stale chat")
        session.add_all([recent, stale])
        session.flush()
        session.add_all(
            [
                Message(
                    conversation_id=recent.id,
                    role=MessageRole.ASSISTANT,
                    content="hello",
                    sources=[{"document_name": "getting-started.pdf", "page": 1}],
                    status=MessageStatus.COMPLETE,
                    created_at=now,
                    latency_ms=1200,
                    first_token_ms=400,
                ),
                Message(
                    conversation_id=stale.id,
                    role=MessageRole.USER,
                    content="old question",
                    status=MessageStatus.COMPLETE,
                    created_at=now - timedelta(hours=2),
                ),
            ]
        )
        session.commit()

    sign_in(admin_user.email)
    stats = client.get("/api/v1/admin/stats")
    assert stats.status_code == 200
    assert stats.json()["documents_total"] == 0
    assert stats.json()["conversations_total"] == 2
    assert stats.json()["conversations_active"] == 1
    assert stats.json()["chat_users"] == 1
    assert stats.json()["messages_total"] == 2
    assert stats.json()["assistant_messages"] == 1
    assert stats.json()["answers_with_sources"] == 1
    assert stats.json()["average_latency_ms"] == 1200
    assert stats.json()["average_first_token_ms"] == 400
    assert stats.json()["top_documents"] == [
        {"document_name": "getting-started.pdf", "citations": 1}
    ]
    assert "recent_activity" in stats.json()

    users = client.get("/api/v1/users")
    assert users.status_code == 200
    assert users.json()["total"] == 2

    logs = client.get("/api/v1/audit-logs")
    assert logs.status_code == 200
    assert any(item["action"] == "USER_LOGGED_IN" for item in logs.json()["items"])

    filtered = client.get("/api/v1/audit-logs", params={"action": "USER_LOGGED_IN"})
    assert filtered.status_code == 200
    assert filtered.json()["items"]
    assert all(item["action"] == "USER_LOGGED_IN" for item in filtered.json()["items"])
    empty = client.get("/api/v1/audit-logs", params={"action": "NO_SUCH_ACTION"})
    assert empty.status_code == 200
    assert empty.json()["total"] == 0

    forbidden = client.patch(f"/api/v1/users/{admin_user.id}", json={"role": "user"})
    assert forbidden.status_code == 400
    allowed = client.patch(
        f"/api/v1/users/{regular_user.id}", json={"role": "admin", "is_active": True}
    )
    assert allowed.status_code == 200
    assert allowed.json()["role"] == "admin"


def test_admin_chat_review_is_admin_only_and_audited(
    api: tuple[FastAPI, TestClient], admin_user: User, regular_user: User, sign_in
) -> None:
    app, client = api
    now = datetime.now(UTC)
    with app.state.session_factory() as session:
        conversation = Conversation(owner_user_id=regular_user.id, title="Citizen question")
        session.add(conversation)
        session.flush()
        session.add_all(
            [
                Message(
                    conversation_id=conversation.id,
                    role=MessageRole.USER,
                    content="How do I get an NOC?",
                    status=MessageStatus.COMPLETE,
                    created_at=now - timedelta(seconds=1),
                ),
                Message(
                    conversation_id=conversation.id,
                    role=MessageRole.ASSISTANT,
                    content="Apply through the One Window Cell.",
                    sources=[{"document": "guide"}],
                    status=MessageStatus.COMPLETE,
                    created_at=now,
                    latency_ms=900,
                    first_token_ms=250,
                ),
            ]
        )
        session.commit()
        conversation_id = conversation.id

    assert client.get("/api/v1/admin/chats").status_code == 401
    sign_in(regular_user.email)
    assert client.get("/api/v1/admin/chats").status_code == 403

    sign_in(admin_user.email)
    listing = client.get("/api/v1/admin/chats")
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    item = listing.json()["items"][0]
    assert item["owner_email"] == regular_user.email
    assert item["message_count"] == 2

    assert client.get(f"/api/v1/admin/chats/{uuid.uuid4()}").status_code == 404
    detail = client.get(f"/api/v1/admin/chats/{conversation_id}")
    assert detail.status_code == 200
    body = detail.json()
    assert [message["role"] for message in body["messages"]] == ["USER", "ASSISTANT"]
    assert body["messages"][1]["source_count"] == 1
    assert body["messages"][1]["latency_ms"] == 900
    assert body["messages"][1]["first_token_ms"] == 250

    logs = client.get("/api/v1/audit-logs", params={"action": "CHAT_TRANSCRIPT_VIEWED"})
    assert logs.status_code == 200
    assert any(entry["target_id"] == str(conversation_id) for entry in logs.json()["items"])


def test_admin_config_get_returns_settings_values(
    api: tuple[FastAPI, TestClient], admin_user: User, reviewer_user: User, sign_in
) -> None:
    _app, client = api
    assert client.get("/api/v1/admin/config").status_code == 401

    sign_in(reviewer_user.email)
    config = client.get("/api/v1/admin/config")
    assert config.status_code == 200
    body = config.json()
    assert body["embedding_model"] == "intfloat/multilingual-e5-small"
    assert body["embedding_dim"] == 384
    assert body["chunk_size_chars"] == 1000
    assert body["chunk_overlap_chars"] == 150
    assert body["retrieval_top_k"] == 5


def test_admin_config_patch_requires_admin(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    reviewer_user: User,
    regular_user: User,
    sign_in,
) -> None:
    _app, client = api
    patch = {"chunk_size_chars": 2000}

    assert client.patch("/api/v1/admin/config", json=patch).status_code == 401

    sign_in(regular_user.email)
    assert client.patch("/api/v1/admin/config", json=patch).status_code == 403

    sign_in(reviewer_user.email)
    assert client.patch("/api/v1/admin/config", json=patch).status_code == 403

    sign_in(admin_user.email)
    assert client.patch("/api/v1/admin/config", json=patch).status_code == 200


def test_admin_config_patch_updates_and_persists(
    api: tuple[FastAPI, TestClient], admin_user: User, sign_in
) -> None:
    app, client = api
    sign_in(admin_user.email)

    updated = client.patch(
        "/api/v1/admin/config",
        json={
            "chunk_size_chars": 2000,
            "chunk_overlap_chars": 300,
            "retrieval_top_k": 8,
        },
    )
    assert updated.status_code == 200, updated.text
    body = updated.json()
    assert body["chunk_size_chars"] == 2000
    assert body["chunk_overlap_chars"] == 300
    assert body["retrieval_top_k"] == 8
    # Embedding values stay read-only (require migration + reprocessing).
    assert body["embedding_model"] == "intfloat/multilingual-e5-small"
    assert body["embedding_dim"] == 384

    with app.state.session_factory() as session:
        size_override = session.get(ConfigOverride, "chunk_size_chars")
        assert size_override is not None
        assert size_override.value == "2000"
        assert size_override.updated_by == admin_user.id
        top_k_override = session.get(ConfigOverride, "retrieval_top_k")
        assert top_k_override is not None
        assert top_k_override.value == "8"

    refreshed = client.get("/api/v1/admin/config")
    assert refreshed.status_code == 200
    assert refreshed.json()["chunk_size_chars"] == 2000
    assert refreshed.json()["retrieval_top_k"] == 8


def test_admin_config_patch_rejects_overlap_ge_size(
    api: tuple[FastAPI, TestClient], admin_user: User, sign_in
) -> None:
    _app, client = api
    sign_in(admin_user.email)

    rejected = client.patch(
        "/api/v1/admin/config",
        json={"chunk_size_chars": 100, "chunk_overlap_chars": 100},
    )
    assert rejected.status_code == 400
    assert rejected.json()["error"]["code"] == "VALIDATION_ERROR"

    rejected = client.patch(
        "/api/v1/admin/config",
        json={"chunk_overlap_chars": 2000},
    )
    assert rejected.status_code == 400
    assert rejected.json()["error"]["code"] == "VALIDATION_ERROR"
