from __future__ import annotations

import uuid

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.db.enums import DocumentStatus, KBAccessLevel
from app.db.models.auth import User
from app.db.models.catalog import Document, DocumentVersion, KnowledgeBase
from app.db.models.rag import Chunk, ChunkEmbedding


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
        shared_id = session.scalar(select(KnowledgeBase.id).where(KnowledgeBase.name == "Shared"))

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


def test_deleting_kb_deletes_its_embeddings_only(
    api: tuple[FastAPI, TestClient],
    admin_user: User,
    sign_in,
) -> None:
    """Deleting a KB cascades through documents, versions, chunks and pgvector embeddings."""
    app, client = api
    sign_in(admin_user.email)
    deleted_kb = client.post(
        "/api/v1/knowledge-bases", json={"name": "Retired", "access_level": "private"}
    ).json()["id"]
    kept_kb = client.post(
        "/api/v1/knowledge-bases", json={"name": "Retained", "access_level": "private"}
    ).json()["id"]

    def _seed(kb_id: str, text: str) -> None:
        with app.state.session_factory() as session:
            doc = Document(
                kb_id=uuid.UUID(kb_id),
                title="Fixture",
                filename="fixture.pdf",
                status=DocumentStatus.INDEXED,
            )
            session.add(doc)
            session.flush()
            version = DocumentVersion(
                document_id=doc.id,
                version_no=1,
                status=DocumentStatus.INDEXED,
                sha256="0" * 64,
                file_path="fixture.pdf",
            )
            session.add(version)
            session.flush()
            doc.active_version_id = version.id
            chunk = Chunk(version_id=version.id, seq=0, text=text, page_start=1, page_end=1)
            session.add(chunk)
            session.flush()
            session.add(
                ChunkEmbedding(chunk_id=chunk.id, model_id="fixture", embedding=[0.1] * 384)
            )
            session.commit()

    _seed(deleted_kb, "retired content")
    _seed(kept_kb, "retained content")

    assert client.delete(f"/api/v1/knowledge-bases/{deleted_kb}").status_code == 204

    with app.state.session_factory() as session:

        def count(model: object) -> int:
            return int(session.scalar(select(func.count()).select_from(model)) or 0)

        assert count(Document) == 1
        assert count(DocumentVersion) == 1
        assert count(Chunk) == 1
        assert count(ChunkEmbedding) == 1
        remaining_chunk = session.scalar(select(Chunk))
        assert remaining_chunk is not None
        assert remaining_chunk.text == "retained content"
