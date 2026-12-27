"""API-level tests for the Redis semantic cache and the FAQ repository."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.db.models.chat import Faq
from app.services.faq_cache import FaqService, SemanticCache
from rag.domain.retrieval import RetrievedChunk


class _VectorProvider:
    """Two-axis provider: 'regulation' text maps to one axis, everything else to the other."""

    model_id = "stub"
    dimension = 2

    def embed_query(self, text: str) -> tuple[float, ...]:
        return (1.0, 0.0) if "regulation" in text.lower() else (0.0, 1.0)

    def embed_passages(self, texts: Sequence[str]) -> tuple[tuple[float, ...], ...]:
        return tuple(self.embed_query(text) for text in texts)


def _chunks(*ids: uuid.UUID) -> tuple[RetrievedChunk, ...]:
    return tuple(
        RetrievedChunk(
            chunk_id=chunk_id,
            document_id=uuid.uuid4(),
            version_id=uuid.uuid4(),
            document_name="doc.pdf",
            page=1,
            text="text",
            score=0.9,
        )
        for chunk_id in ids
    )


def test_semantic_cache_is_scoped_to_the_evidence_set(
    api: tuple[FastAPI, TestClient], test_settings
) -> None:
    app, _client = api
    first, second = uuid.uuid4(), uuid.uuid4()
    cache = SemanticCache(app.state.redis, test_settings, _VectorProvider())
    try:
        cache.store("What do the building regulations say?", _chunks(first), "Grounded.", [])
        hit = cache.lookup("Tell me about building regulations", _chunks(first))
        assert hit is not None
        assert hit.answer == "Grounded."
        assert hit.similarity > 0.99

        assert cache.lookup("Tell me about building regulations", _chunks(second)) is None
        assert cache.lookup("What is the weather today?", _chunks(first)) is None
    finally:
        app.state.redis.delete("semcache:entries", "semcache:recent")


def test_repeated_questions_become_public_faqs(api: tuple[FastAPI, TestClient]) -> None:
    app, client = api
    with app.state.session_factory() as session:
        service = FaqService(session, app.state.settings)
        for _ in range(3):
            service.record("How do I apply for plot allocation?", "Use the One Window portal.", [])
        service.record("A one-off question?", "Only once.", [])
    with app.state.session_factory() as session:
        assert session.query(Faq).count() == 2

    response = client.get("/api/v1/public/faqs")
    assert response.status_code == 200, response.text
    body = response.json()
    assert [item["question"] for item in body] == ["How do I apply for plot allocation?"]
    assert body[0]["hit_count"] == 3
    assert body[0]["answer"] == "Use the One Window portal."
