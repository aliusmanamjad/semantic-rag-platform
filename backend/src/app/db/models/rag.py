from __future__ import annotations

import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.config import get_settings
from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.db.enums import DecisionOutcome, DuplicateLevel, DuplicateStatus, db_enum

EMBEDDING_DIM = get_settings().embedding_dim


class Chunk(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "chunks"

    version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    seq: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    page_start: Mapped[int] = mapped_column(Integer, nullable=False)
    page_end: Mapped[int] = mapped_column(Integer, nullable=False)

    __table_args__ = (
        UniqueConstraint("version_id", "seq", name="uq_chunks_sequence"),
        CheckConstraint("seq >= 0", name="chunks_seq_nonnegative"),
        CheckConstraint("page_start > 0", name="chunks_page_start_positive"),
        CheckConstraint("page_end >= page_start", name="chunks_page_range_valid"),
    )


class ChunkEmbedding(Base):
    __tablename__ = "chunk_embeddings"

    chunk_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("chunks.id", ondelete="CASCADE"), primary_key=True
    )
    model_id: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBEDDING_DIM), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default="now()", nullable=False
    )


class DuplicateCandidate(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "duplicate_candidates"

    source_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    matched_version_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("document_versions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    level: Mapped[DuplicateLevel] = mapped_column(
        db_enum(DuplicateLevel), nullable=False, index=True
    )
    score: Mapped[float] = mapped_column(Float, nullable=False)
    status: Mapped[DuplicateStatus] = mapped_column(
        db_enum(DuplicateStatus), nullable=False, default=DuplicateStatus.PENDING, index=True
    )

    __table_args__ = (
        UniqueConstraint(
            "source_version_id", "matched_version_id", name="uq_duplicate_candidates_pair"
        ),
        CheckConstraint(
            "source_version_id <> matched_version_id", name="duplicate_candidates_distinct_versions"
        ),
        CheckConstraint("score >= 0 AND score <= 1", name="duplicate_candidates_score_range"),
    )


class DuplicateDecision(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "duplicate_decisions"

    candidate_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("duplicate_candidates.id", ondelete="CASCADE"), nullable=False, index=True
    )
    outcome: Mapped[DecisionOutcome] = mapped_column(db_enum(DecisionOutcome), nullable=False)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default="now()", nullable=False
    )
    extra: Mapped[dict[str, object] | None] = mapped_column("metadata", JSONB, nullable=True)
