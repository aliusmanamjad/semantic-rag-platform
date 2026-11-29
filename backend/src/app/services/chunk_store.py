"""Database adapter for chunk persistence; ORM objects never leave this module."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.db.models.catalog import PageExtraction
from app.db.models.rag import Chunk as ChunkModel
from app.services.artifact_paths import resolved_artifact
from rag.domain.chunking import Chunk, ChunkSource
from rag.domain.errors import ProcessingError


def load_chunk_sources(
    factory: sessionmaker[Session], settings: Settings, version_id: uuid.UUID
) -> tuple[ChunkSource, ...]:
    """Load normalized page text for chunking without leaking ORM objects."""
    with factory() as session:
        rows = session.scalars(
            select(PageExtraction)
            .where(PageExtraction.version_id == version_id)
            .order_by(PageExtraction.page_no)
        ).all()
        sources: list[ChunkSource] = []
        for row in rows:
            path = resolved_artifact(row.text_path, settings)
            if not path.is_file():
                raise ProcessingError(f"Page text for page {row.page_no} is missing.")
            sources.append(ChunkSource(page_no=row.page_no, text=path.read_text(encoding="utf-8")))
        return tuple(sources)


def persist_chunks(
    factory: sessionmaker[Session], version_id: uuid.UUID, chunks: Sequence[Chunk]
) -> int:
    """Replace one version's chunks atomically; retry never leaves stale rows."""
    with factory() as session:
        session.execute(delete(ChunkModel).where(ChunkModel.version_id == version_id))
        for chunk in chunks:
            if chunk.version_id != version_id:
                raise ProcessingError("Chunk belongs to a different document version.")
            session.add(
                ChunkModel(
                    version_id=version_id,
                    seq=chunk.seq,
                    text=chunk.text,
                    page_start=chunk.page_start,
                    page_end=chunk.page_end,
                )
            )
        session.commit()
    return len(chunks)


__all__ = ["load_chunk_sources", "persist_chunks"]
