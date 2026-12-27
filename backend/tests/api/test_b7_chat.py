"""B7 API tests: SSE chat, persistence, public isolation and API keys."""

from __future__ import annotations

import json
import uuid
from collections.abc import Sequence

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.config import Settings
from app.db.enums import DocumentStatus, KBAccessLevel
from app.db.models.auth import User
from app.db.models.catalog import Document, DocumentVersion, KnowledgeBase
from app.db.models.rag import Chunk, ChunkEmbedding
from app.schemas.chat import RagQueryRequest
from app.services.access import AccessContext
from app.services.chat import ChatService
from app.services.retrieval import RetrievalService
from rag.services import create_answer_service
from tests.b7_support import FailingLlmProvider, FakeLlmProvider

pytestmark = pytest.mark.api


def _seed_indexed_doc(
    app: FastAPI, settings: Settings, name: str, level: KBAccessLevel
) -> uuid.UUID:
    with app.state.session_factory() as session:
        kb = KnowledgeBase(name=name, access_level=level)
        session.add(kb)
        session.flush()
        document = Document(
            kb_id=kb.id,
            title="Policy",
            filename="policy.pdf",
            status=DocumentStatus.INDEXED,
        )
        session.add(document)
        session.flush()
        version = DocumentVersion(
            document_id=document.id,
            version_no=1,
            status=DocumentStatus.INDEXED,
            sha256="0" * 64,
            file_path="immutable/policy.pdf",
            page_count=1,
        )
        session.add(version)
        session.flush()
        document.active_version_id = version.id
        chunk = Chunk(
            version_id=version.id,
            seq=0,
            text="The retention policy is immutable.",
            page_start=1,
            page_end=1,
        )
        session.add(chunk)
        session.flush()
        session.add(
            ChunkEmbedding(
                chunk_id=chunk.id,
                model_id=settings.embedding_model,
                embedding=[1.0] + [0.0] * (settings.embedding_dim - 1),
            )
        )
        session.commit()
        return chunk.id


def _events(response: TestClient | object) -> list[dict[str, object]]:
    lines = response.text.splitlines()
    return [json.loads(line.removeprefix("data: ")) for line in lines if line.startswith("data: ")]


def _answer(events: Sequence[dict[str, object]]) -> dict[str, object]:
    done = next(item for item in events if item["type"] == "done")
    return done["answer"]


def test_rag_chat_streams_grounded_answer_and_persists_messages(
    api: tuple[FastAPI, TestClient], admin_user: User, sign_in, test_settings: Settings
) -> None:
    app, client = api
    sign_in(admin_user.email)
    chunk_id = _seed_indexed_doc(app, test_settings, "ChatKB", KBAccessLevel.AUTHENTICATED)
    app.state.llm_provider = FakeLlmProvider([f"The retention policy is immutable [{chunk_id}]."])

    response = client.post("/api/v1/rag/chat", json={"question": "immutably"})

    assert response.status_code == 200, response.text
    assert response.headers["content-type"].startswith("text/event-stream")
    events = _events(response)
    event_types = [event["type"] for event in events]
    assert event_types[0] == "sources"
    assert event_types[-1] == "done"
    assert event_types[1:-1] and all(kind == "token" for kind in event_types[1:-1])
    answer = _answer(events)
    assert answer["evidence_level"] == "GROUNDED"
    assert answer["confidence"] == "HIGH"
    assert answer["sources"][0]["chunk_id"] == str(chunk_id)

    conversations = client.get("/api/v1/conversations").json()
    assert conversations["total"] == 1
    conversation_id = conversations["items"][0]["id"]
    messages = client.get(f"/api/v1/conversations/{conversation_id}/messages").json()
    assert [item["role"] for item in messages["items"]] == ["user", "assistant"]
    assert all(item["status"] == "complete" for item in messages["items"])
    assert messages["items"][1]["sources"][0]["chunk_id"] == str(chunk_id)


def test_rag_chat_requires_authentication(
    api: tuple[FastAPI, TestClient], test_settings: Settings
) -> None:
    _seed_indexed_doc(api[0], test_settings, "AnonChatKB", KBAccessLevel.PUBLIC)

    response = api[1].post("/api/v1/rag/chat", json={"question": "immutably"})

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_no_evidence_skips_llm_and_reports_uncertainty(
    api: tuple[FastAPI, TestClient],
    regular_user: User,
    sign_in,
    test_settings: Settings,
    llm_provider: FakeLlmProvider,
) -> None:
    app, client = api
    sign_in(regular_user.email)
    _seed_indexed_doc(app, test_settings, "HiddenChatKB", KBAccessLevel.PRIVATE)

    response = client.post("/api/v1/rag/chat", json={"question": "immutably"})

    assert response.status_code == 200, response.text
    answer = _answer(_events(response))
    assert answer["evidence_level"] == "NO_EVIDENCE"
    assert answer["sources"] == []
    assert llm_provider.calls == []


def test_llm_failure_streams_error_and_incomplete_message(
    api: tuple[FastAPI, TestClient], admin_user: User, sign_in, test_settings: Settings
) -> None:
    app, client = api
    sign_in(admin_user.email)
    _seed_indexed_doc(app, test_settings, "FailChatKB", KBAccessLevel.AUTHENTICATED)
    app.state.llm_provider = FailingLlmProvider()

    response = client.post("/api/v1/rag/chat", json={"question": "immutably"})

    assert response.status_code == 200, response.text
    events = _events(response)
    assert events[-1]["type"] == "error"
    assert events[-1]["code"] == "SERVICE_UNAVAILABLE"
    messages = client.get("/api/v1/conversations").json()
    conversation_id = messages["items"][0]["id"]
    stored = client.get(f"/api/v1/conversations/{conversation_id}/messages").json()
    assert stored["items"][1]["status"] == "incomplete"


def test_disconnect_persists_incomplete_assistant_message(
    api: tuple[FastAPI, TestClient], admin_user: User, sign_in, test_settings: Settings
) -> None:
    app, client = api
    sign_in(admin_user.email)
    chunk_id = _seed_indexed_doc(app, test_settings, "DisconnectKB", KBAccessLevel.AUTHENTICATED)
    app.state.llm_provider = FakeLlmProvider([f"The retention policy is immutable [{chunk_id}]."])
    service = ChatService(
        app.state.settings,
        app.state.session_factory,
        RetrievalService(
            app.state.settings, app.state.session_factory, app.state.embedding_provider
        ),
        create_answer_service(
            config=app.state.settings.answer_config,
            llm_config=app.state.settings.llm_config,
            provider=app.state.llm_provider,
        ),
        app.state.public_chat_store,
    )

    prepared = service.prepare(
        RagQueryRequest(question="immutably"), AccessContext(user=admin_user)
    )
    stream = service.stream(prepared, AccessContext(user=admin_user))
    next(stream)
    stream.close()

    stored = client.get("/api/v1/conversations").json()
    conversation_id = stored["items"][0]["id"]
    messages = client.get(f"/api/v1/conversations/{conversation_id}/messages").json()
    assert messages["items"][1]["status"] == "incomplete"


def test_conversation_is_owner_scoped(
    api: tuple[FastAPI, TestClient], regular_user: User, admin_user: User, sign_in
) -> None:
    _, client = api
    sign_in(regular_user.email)
    created = client.post("/api/v1/conversations", json={"title": "Private"}).json()
    conversation_id = created["id"]

    sign_in(admin_user.email)
    assert client.get(f"/api/v1/conversations/{conversation_id}").status_code == 404
    assert client.get(f"/api/v1/conversations/{conversation_id}/messages").status_code == 404
    assert client.delete(f"/api/v1/conversations/{conversation_id}").status_code == 404


def test_public_chat_is_disabled_until_enabled(
    api: tuple[FastAPI, TestClient], test_settings: Settings
) -> None:
    assert api[1].post("/api/v1/public/sessions").status_code == 404

    api[0].state.settings.public_chat_enabled = True
    response = api[1].post("/api/v1/public/sessions")

    assert response.status_code == 201, response.text
    assert "expires_at" in response.json()
    assert "pubsid" in response.cookies
    # A browser with a live cookie gets its existing session back, not a new one.
    again = api[1].post("/api/v1/public/sessions")
    assert again.status_code == 201
    assert again.json()["expires_at"] == response.json()["expires_at"]


def test_public_chat_uses_public_kb_only(
    api: tuple[FastAPI, TestClient], test_settings: Settings
) -> None:
    app, client = api
    app.state.settings.public_chat_enabled = True
    _seed_indexed_doc(app, test_settings, "PublicChatKB", KBAccessLevel.PUBLIC)
    chunk_id = _seed_indexed_doc(app, test_settings, "PrivateChatKB", KBAccessLevel.PRIVATE)
    app.state.llm_provider = FakeLlmProvider([f"Public answer [{chunk_id}]."])

    assert client.post("/api/v1/public/chat", json={"question": "immutably"}).status_code == 401
    assert client.post("/api/v1/public/sessions").status_code == 201
    reg = client.post(
        "/api/v1/public/uat/identity",
        json={"name": "Ali", "contact": "ali@example.com"},
    )
    assert reg.status_code == 201, reg.text

    response = client.post("/api/v1/public/chat", json={"question": "immutably"})

    assert response.status_code == 200, response.text
    sources = _events(response)[0]["sources"]
    assert len(sources) == 1
    assert sources[0]["document_name"] == "Policy"
    assert sources[0]["chunk_id"] != str(chunk_id)


def test_public_chat_short_circuits_without_public_evidence(
    api: tuple[FastAPI, TestClient],
    test_settings: Settings,
    llm_provider: FakeLlmProvider,
) -> None:
    app, client = api
    app.state.settings.public_chat_enabled = True
    _seed_indexed_doc(app, test_settings, "PrivateOnlyKB", KBAccessLevel.PRIVATE)

    assert client.post("/api/v1/public/sessions").status_code == 201
    reg = client.post(
        "/api/v1/public/uat/identity",
        json={"name": "Ali", "contact": "ali@example.com"},
    )
    assert reg.status_code == 201, reg.text
    response = client.post("/api/v1/public/chat", json={"question": "immutably"})

    assert response.status_code == 200, response.text
    answer = _answer(_events(response))
    assert answer["evidence_level"] == "NO_EVIDENCE"
    assert answer["confidence"] == "LOW"
    assert answer["sources"] == []
    assert llm_provider.calls == []


def test_public_chat_reports_medium_confidence_for_partial_grounding(
    api: tuple[FastAPI, TestClient], test_settings: Settings
) -> None:
    app, client = api
    app.state.settings.public_chat_enabled = True
    chunk_id = _seed_indexed_doc(app, test_settings, "PublicConfidenceKB", KBAccessLevel.PUBLIC)
    unknown = uuid.uuid4()
    app.state.llm_provider = FakeLlmProvider(
        [f"The retention policy is immutable [{chunk_id}] invented [{unknown}]."]
    )
    assert client.post("/api/v1/public/sessions").status_code == 201
    reg = client.post(
        "/api/v1/public/uat/identity",
        json={"name": "Ali", "contact": "ali@example.com"},
    )
    assert reg.status_code == 201, reg.text

    response = client.post("/api/v1/public/chat", json={"question": "immutably"})

    assert response.status_code == 200, response.text
    answer = _answer(_events(response))
    assert answer["evidence_level"] == "UNCERTAIN"
    assert answer["confidence"] == "MEDIUM"
    assert str(unknown) not in str(answer["answer"])


def test_api_client_key_is_scoped_and_revocable(
    api: tuple[FastAPI, TestClient], admin_user: User, sign_in, test_settings: Settings
) -> None:
    app, client = api
    sign_in(admin_user.email)
    _seed_indexed_doc(app, test_settings, "KeyedKB", KBAccessLevel.PUBLIC)
    with app.state.session_factory() as session:
        kb_id = session.scalar(select(KnowledgeBase.id).where(KnowledgeBase.name == "KeyedKB"))
    assert kb_id is not None

    created = client.post("/api/v1/api-clients", json={"name": "reader", "kb_ids": [str(kb_id)]})
    assert created.status_code == 201, created.text
    key = created.json()["key"]
    assert "key" not in client.get("/api/v1/api-clients").json()[0]

    keyed = TestClient(app)
    response = keyed.post(
        "/api/v1/rag/chat", json={"question": "immutably"}, headers={"X-API-Key": key}
    )
    assert response.status_code == 200, response.text
    assert _answer(_events(response))["sources"]

    client.delete(f"/api/v1/api-clients/{created.json()['id']}")
    denied = keyed.post(
        "/api/v1/rag/chat", json={"question": "immutably"}, headers={"X-API-Key": key}
    )
    assert denied.status_code == 401


def test_regular_user_cannot_manage_api_clients(
    api: tuple[FastAPI, TestClient], regular_user: User, sign_in, test_settings: Settings
) -> None:
    _, client = api
    sign_in(regular_user.email)
    assert client.get("/api/v1/api-clients").status_code == 403
    assert client.post("/api/v1/api-clients", json={"name": "x", "kb_ids": []}).status_code == 403


def test_b7_contract_paths_are_registered(api: tuple[FastAPI, TestClient]) -> None:
    paths = set(api[0].openapi()["paths"])

    # Temporary UAT endpoints added for presentation.
    assert len(paths) >= 47
    assert {
        "/api/v1/conversations",
        "/api/v1/conversations/{conversation_id}",
        "/api/v1/conversations/{conversation_id}/messages",
        "/api/v1/rag/chat",
        "/api/v1/public/sessions",
        "/api/v1/public/chat",
        "/api/v1/api-clients",
        "/api/v1/api-clients/{client_id}",
        "/api/v1/documents/{doc_id}/restore",
        "/api/v1/documents/{doc_id}/chunks",
        "/api/v1/documents/web-captures",
        "/api/v1/documents/web-ingest",
        "/api/v1/documents/attention/ocr",
        "/api/v1/documents/attention/failed-jobs",
        "/api/v1/admin/chats",
        "/api/v1/admin/chats/{conversation_id}",
        "/api/v1/users/{user_id}/kb-access",
        "/api/v1/llm-models",
        "/api/v1/llm-models/{model_id}",
        "/api/v1/llm-assignments",
        "/api/v1/llm-assignments/{assignment_id}",
        "/api/v1/public/faqs",
        "/api/v1/feedback",
        "/api/v1/public/feedback",
    }.issubset(paths)
