"""Database adapter for duplicate detection; ORM objects never leave this module."""

from __future__ import annotations

import uuid
from collections.abc import Sequence

from sqlalchemy import select, update
from sqlalchemy.orm import Session, sessionmaker

from app.db.enums import DocumentStatus
from app.db.models.catalog import Document, DocumentVersion
from app.db.models.rag import DuplicateCandidate
from rag.domain.dedupe import ComparableVersion, DuplicateMatch

_EXCLUDED = (DocumentStatus.REJECTED, DocumentStatus.FAILED)


def load_candidates(
    factory: sessionmaker[Session], version_id: uuid.UUID
) -> tuple[ComparableVersion, ...]:
    """Load comparable versions from the same knowledge base in SQL."""
    with factory() as session:
        source = session.get(DocumentVersion, version_id)
        document = session.get(Document, source.document_id) if source is not None else None
        if source is None or document is None:
            return ()
        rows = session.execute(
            select(DocumentVersion)
            .join(Document, DocumentVersion.document_id == Document.id)
            .where(
                Document.kb_id == document.kb_id,
                Document.archived_at.is_(None),
                DocumentVersion.id != version_id,
                DocumentVersion.status.notin_(_EXCLUDED),
            )
            .order_by(DocumentVersion.created_at.desc())
        ).scalars()
        return tuple(
            ComparableVersion(
                version_id=row.id,
                sha256=row.sha256,
                text_sha256=row.text_sha256,
                minhash=tuple(row.minhash) if row.minhash else None,
            )
            for row in rows
        )


def persist_detection(
    factory: sessionmaker[Session],
    version_id: uuid.UUID,
    minhash: tuple[int, ...] | None,
    matches: Sequence[DuplicateMatch],
) -> None:
    """Store the signature and insert only candidates that are not yet recorded."""
    with factory() as session:
        if minhash is not None:
            session.execute(
                update(DocumentVersion)
                .where(DocumentVersion.id == version_id)
                .values(minhash=list(minhash))
            )
        existing = set(
            session.scalars(
                select(DuplicateCandidate.matched_version_id).where(
                    DuplicateCandidate.source_version_id == version_id
                )
            )
        )
        for match in matches:
            if match.matched_version_id in existing:
                continue
            session.add(
                DuplicateCandidate(
                    source_version_id=version_id,
                    matched_version_id=match.matched_version_id,
                    level=match.level,
                    score=match.score,
                )
            )
        session.commit()


__all__ = ["load_candidates", "persist_detection"]
