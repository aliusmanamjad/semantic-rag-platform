from __future__ import annotations

import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.db.enums import DocumentStatus, DuplicateLevel, KBAccessLevel
from app.db.models.auth import User
from app.db.models.catalog import Document, DocumentVersion, KnowledgeBase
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
    _app, client = api
    assert client.get("/api/v1/admin/stats").status_code == 401
    sign_in(regular_user.email)
    assert client.get("/api/v1/admin/stats").status_code == 403

    sign_in(admin_user.email)
    stats = client.get("/api/v1/admin/stats")
    assert stats.status_code == 200
    assert stats.json()["documents_total"] == 0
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
