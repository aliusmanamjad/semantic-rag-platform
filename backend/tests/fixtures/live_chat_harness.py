"""Reproducible live-chat verification harness; never used by the product app.

It runs the real FastAPI app, real PostgreSQL/pgvector and real Redis with
deterministic test doubles for the embedding and LLM ports. Use it only to
verify the browser UI wire path; do not treat the fixture answer as product data.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import Iterator, Sequence

from fastapi import FastAPI
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.enums import DocumentStatus, KBAccessLevel
from app.db.models import rag as rag_models  # noqa: F401 - register tables
from app.db.models.catalog import Document, DocumentVersion, KnowledgeBase
from app.db.models.rag import Chunk, ChunkEmbedding
from app.db.session import create_db_engine, create_session_factory
from app.main import create_app
from rag.domain.errors import ServiceUnavailableError
from rag.domain.llm import LlmConfig, LlmMessage

logger = logging.getLogger(__name__)

KB_ID = uuid.UUID("22222222-3333-4444-5555-666666666666")
DOCUMENT_ID = uuid.UUID("33333333-4444-5555-6666-777777777777")
VERSION_ID = uuid.UUID("44444444-5555-6666-7777-888888888888")
CHUNK_ID = uuid.UUID("11111111-2222-3333-4444-555555555555")

_ANSWER = (
    f"The retention policy is immutable. Original documents are never overwritten. [{CHUNK_ID}]"
)


class ScriptedEmbeddingProvider:
    """Map retention questions and their fixture chunk to the same vector."""

    def __init__(self, model_id: str, dimension: int) -> None:
        self._model_id = model_id
        self._dimension = dimension

    @property
    def model_id(self) -> str:
        return self._model_id

    @property
    def dimension(self) -> int:
        return self._dimension

    def embed_query(self, text: str) -> tuple[float, ...]:
        return self._vector(text)

    def embed_passages(self, texts: Sequence[str]) -> tuple[tuple[float, ...], ...]:
        return tuple(self._vector(text) for text in texts)

    def _vector(self, text: str) -> tuple[float, ...]:
        values = [0.0] * self._dimension
        index = 0 if "retention" in text.lower() or "immutab" in text.lower() else 3
        values[index] = 1.0
        return tuple(values)


class ScriptedLlmProvider:
    """Emit slow, incremental tokens and a deterministic service failure."""

    @property
    def model_id(self) -> str:
        return "live-chat-fixture"

    def stream(self, messages: Sequence[LlmMessage], config: LlmConfig) -> Iterator[str]:
        _ = config
        user_text = next(
            (message.content for message in reversed(messages) if message.role == "user"), ""
        )
        if "/error" in user_text.lower():
            raise ServiceUnavailableError("The language model is unavailable.")
        for word in _ANSWER.split(" "):
            yield f"{word} "


def create_live_app(settings: Settings | None = None) -> FastAPI:
    """Create the real app with deterministic ports for browser verification."""
    resolved = settings or get_settings()
    embedding = ScriptedEmbeddingProvider(resolved.embedding_model, resolved.embedding_dim)
    return create_app(
        resolved,
        embedding_provider=embedding,
        llm_provider=ScriptedLlmProvider(),
    )


def seed_live_chat(settings: Settings | None = None) -> None:
    """Create one public, indexed fixture document in the real database."""
    resolved = settings or get_settings()
    engine = create_db_engine(resolved)
    factory = create_session_factory(engine)
    try:
        with factory() as session:
            _upsert_indexed_document(session, resolved)
            session.commit()
    finally:
        engine.dispose()
    logger.info("Seeded live chat fixture", extra={"chunk_id": str(CHUNK_ID)})


def _upsert_indexed_document(session: Session, settings: Settings) -> None:
    kb = session.get(KnowledgeBase, KB_ID)
    if kb is None:
        session.add(
            KnowledgeBase(
                id=KB_ID,
                name="Live Chat Verification",
                description="Fixture data used only by live browser verification.",
                access_level=KBAccessLevel.PUBLIC,
            )
        )
    else:
        kb.access_level = KBAccessLevel.PUBLIC
    session.flush()

    document = session.get(Document, DOCUMENT_ID)
    if document is None:
        session.add(
            Document(
                id=DOCUMENT_ID,
                kb_id=KB_ID,
                title="live-chat-fixture.pdf",
                filename="live-chat-fixture.pdf",
                status=DocumentStatus.INDEXED,
                sha256="a" * 64,
                page_count=1,
            )
        )
    else:
        document.status = DocumentStatus.INDEXED
        document.title = "live-chat-fixture.pdf"

    version = session.get(DocumentVersion, VERSION_ID)
    if version is None:
        session.add(
            DocumentVersion(
                id=VERSION_ID,
                document_id=DOCUMENT_ID,
                version_no=1,
                status=DocumentStatus.INDEXED,
                sha256="b" * 64,
                file_path="fixture/live-chat-fixture.pdf",
                page_count=1,
            )
        )
    else:
        version.status = DocumentStatus.INDEXED

    session.flush()
    document = session.get(Document, DOCUMENT_ID)
    if document is not None:
        document.active_version_id = VERSION_ID

    chunk = session.get(Chunk, CHUNK_ID)
    if chunk is None:
        chunk = Chunk(
            id=CHUNK_ID,
            version_id=VERSION_ID,
            seq=0,
            text="The retention policy is immutable.",
            page_start=1,
            page_end=1,
        )
        session.add(chunk)
    else:
        chunk.version_id = VERSION_ID
        chunk.text = "The retention policy is immutable."
        chunk.page_start = 1
        chunk.page_end = 1
    session.flush()

    vector = ScriptedEmbeddingProvider(
        settings.embedding_model, settings.embedding_dim
    ).embed_passages((chunk.text,))[0]
    embedding = session.get(ChunkEmbedding, CHUNK_ID)
    if embedding is None:
        session.add(
            ChunkEmbedding(
                chunk_id=CHUNK_ID,
                model_id=settings.embedding_model,
                embedding=list(vector),
            )
        )
    else:
        embedding.model_id = settings.embedding_model
        embedding.embedding = list(vector)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    seed_live_chat()
