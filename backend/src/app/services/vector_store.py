"""pgvector adapter: SQL-filtered search and resumable vector upserts."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.db.enums import DocumentStatus
from app.db.models.catalog import Document, DocumentVersion
from app.db.models.rag import Chunk, ChunkEmbedding
from rag.domain.embedding import EmbeddableChunk, EmbeddedChunk
from rag.domain.errors import ProcessingError
from rag.domain.retrieval import RetrievalCandidate, RetrievalConfig, RetrievalRequest


def load_embeddable_chunks(
    factory: sessionmaker[Session], version_id: uuid.UUID, *, model_id: str | None = None
) -> tuple[EmbeddableChunk, ...]:
    """Load chunk IDs and text, skipping chunks already stored for `model_id`."""
    with factory() as session:
        rows = session.scalars(
            select(Chunk).where(Chunk.version_id == version_id).order_by(Chunk.seq)
        ).all()
        embedded: set[uuid.UUID] = set()
        if model_id is not None:
            embedded = set(
                session.scalars(
                    select(ChunkEmbedding.chunk_id).where(
                        ChunkEmbedding.chunk_id.in_(
                            select(Chunk.id).where(Chunk.version_id == version_id)
                        ),
                        ChunkEmbedding.model_id == model_id,
                    )
                ).all()
            )
        return tuple(
            EmbeddableChunk(chunk_id=row.id, text=row.text)
            for row in rows
            if row.id not in embedded
        )


class PgVectorStore:
    """Store vectors in one fixed-dimension column and search with HNSW."""

    def __init__(self, factory: sessionmaker[Session], settings: Settings) -> None:
        self._factory = factory
        self._settings = settings

    def clear_other_models(self, version_id: uuid.UUID, model_id: str) -> None:
        """Remove stale model vectors before a new model writes this version."""
        with self._factory() as session, session.begin():
            session.execute(
                delete(ChunkEmbedding).where(
                    ChunkEmbedding.chunk_id.in_(
                        select(Chunk.id).where(Chunk.version_id == version_id)
                    ),
                    ChunkEmbedding.model_id != model_id,
                )
            )

    def upsert(self, version_id: uuid.UUID, vectors: Sequence[EmbeddedChunk]) -> int:
        """Insert missing vectors after validating chunk ownership and model consistency."""
        if not vectors:
            return 0
        model_ids = {vector.model_id for vector in vectors}
        if len(model_ids) != 1:
            raise ProcessingError("A batch cannot mix embedding models.")
        model_id = model_ids.pop()
        with self._factory() as session, session.begin():
            valid = set(
                session.scalars(select(Chunk.id).where(Chunk.version_id == version_id)).all()
            )
            if any(vector.chunk_id not in valid for vector in vectors):
                raise ProcessingError("A vector belongs to a different document version.")
            chunk_ids = [vector.chunk_id for vector in vectors]
            existing = set(
                session.scalars(
                    select(ChunkEmbedding.chunk_id).where(
                        ChunkEmbedding.chunk_id.in_(chunk_ids),
                        ChunkEmbedding.model_id == model_id,
                    )
                ).all()
            )
            session.execute(
                delete(ChunkEmbedding).where(
                    ChunkEmbedding.chunk_id.in_(chunk_ids),
                    ChunkEmbedding.model_id != model_id,
                )
            )
            for vector in vectors:
                if vector.chunk_id not in existing:
                    session.add(
                        ChunkEmbedding(
                            chunk_id=vector.chunk_id,
                            model_id=vector.model_id,
                            embedding=list(vector.vector),
                        )
                    )
        return len(chunk_ids) - len(existing)

    def search(
        self,
        query_vector: tuple[float, ...],
        request: RetrievalRequest,
        config: RetrievalConfig,
    ) -> tuple[RetrievalCandidate, ...]:
        """Return SQL-filtered candidates from active, indexed versions only."""
        if not request.allowed_kb_ids:
            return ()
        if request.kb_id is not None and request.kb_id not in request.allowed_kb_ids:
            return ()
        if len(query_vector) != self._settings.embedding_dim:
            raise ProcessingError("The query vector dimension does not match configuration.")
        distance = ChunkEmbedding.embedding.cosine_distance(list(query_vector))
        statement = (
            select(
                Chunk.id.label("chunk_id"),
                Document.id.label("document_id"),
                DocumentVersion.id.label("version_id"),
                Document.title.label("document_name"),
                Chunk.page_start.label("page"),
                Chunk.text.label("text"),
                (1 - distance).label("score"),
                Document.kb_id.label("kb_id"),
            )
            .select_from(ChunkEmbedding)
            .join(Chunk, Chunk.id == ChunkEmbedding.chunk_id)
            .join(DocumentVersion, DocumentVersion.id == Chunk.version_id)
            .join(Document, Document.id == DocumentVersion.document_id)
            .where(
                ChunkEmbedding.model_id == self._settings.embedding_model,
                # The active version is the retrieval contract: a newer version
                # may be processing or awaiting duplicate review without hiding
                # content that is already indexed and published.
                DocumentVersion.status == DocumentStatus.INDEXED,
                Document.archived_at.is_(None),
                Document.active_version_id == DocumentVersion.id,
                Document.kb_id.in_(request.allowed_kb_ids),
            )
            .order_by(distance.asc(), Chunk.id.asc())
            .limit(config.top_k)
        )
        if request.kb_id is not None:
            statement = statement.where(Document.kb_id == request.kb_id)
        if request.document_id is not None:
            statement = statement.where(Document.id == request.document_id)
        with self._factory() as session, session.begin():
            session.execute(
                text("SELECT set_config('hnsw.ef_search', :value, true)"),
                {"value": str(config.ef_search)},
            )
            rows = session.execute(statement).all()
        return tuple(
            RetrievalCandidate(
                chunk_id=row.chunk_id,
                document_id=row.document_id,
                version_id=row.version_id,
                document_name=row.document_name,
                page=row.page,
                text=row.text,
                score=float(row.score),
                kb_id=row.kb_id,
            )
            for row in rows
        )


__all__ = ["PgVectorStore", "load_embeddable_chunks"]
