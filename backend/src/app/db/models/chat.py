from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin
from app.db.enums import MessageRole, MessageStatus, db_enum


class Conversation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "conversations"

    owner_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True
    )
    public_session_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("public_sessions.id", ondelete="CASCADE"), nullable=True, index=True
    )
    title: Mapped[str] = mapped_column(Text, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "(owner_user_id IS NULL) <> (public_session_id IS NULL)",
            name="conversations_single_owner",
        ),
    )


class Message(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "messages"

    conversation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[MessageRole] = mapped_column(db_enum(MessageRole), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    sources: Mapped[list[dict[str, object]] | None] = mapped_column(JSONB, nullable=True)
    status: Mapped[MessageStatus] = mapped_column(
        db_enum(MessageStatus), nullable=False, default=MessageStatus.COMPLETE, index=True
    )
    latency_ms: Mapped[int | None] = mapped_column(nullable=True)
    first_token_ms: Mapped[int | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default="now()", nullable=False
    )


class Faq(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """A repeated question with its latest grounded answer; kept in the library."""

    __tablename__ = "faqs"

    question: Mapped[str] = mapped_column(Text, nullable=False)
    normalized: Mapped[str] = mapped_column(String(500), nullable=False, unique=True)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    sources: Mapped[list[dict[str, object]]] = mapped_column(JSONB, nullable=False)
    hit_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)


class UatFeedback(UUIDPrimaryKeyMixin, Base):
    """A UAT user's approve/disapprove verdict on one assistant answer."""

    __tablename__ = "uat_feedback"

    message_ref: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    verdict: Mapped[str] = mapped_column(String(16), nullable=False)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    actor_user_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    public_session_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("public_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    __table_args__ = (
        CheckConstraint("verdict in ('approved', 'disapproved')", name="uat_feedback_verdict"),
    )


class UatTranscript(UUIDPrimaryKeyMixin, Base):
    """Temporary UAT record: one public question, its answer and optional verdict."""

    __tablename__ = "uat_transcripts"

    message_ref: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    question: Mapped[str] = mapped_column(Text, nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    verdict: Mapped[str | None] = mapped_column(String(16), nullable=True)
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)
    participant_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    participant_contact: Mapped[str] = mapped_column(String(200), nullable=False)
    confidence: Mapped[str | None] = mapped_column(String(16), nullable=True)
    evidence_level: Mapped[str | None] = mapped_column(String(32), nullable=True)
    sources: Mapped[list[dict[str, object]] | None] = mapped_column(JSONB, nullable=True)
    execution_trace: Mapped[dict[str, object] | None] = mapped_column(JSONB, nullable=True)
    public_session_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("public_sessions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
    feedback_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "verdict is null or verdict in ('approved', 'disapproved')",
            name="uat_transcripts_verdict",
        ),
        UniqueConstraint(
            "public_session_id", "message_ref", name="uq_uat_transcript_session_message"
        ),
    )
