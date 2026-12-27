"""temporary UAT participant identity and per-question transcripts

Revision ID: k9f0a1b2c3d4
Revises: j8e9f0a1b2c3
Create Date: 2026-12-27 00:00:00.000000

Temporary presentation/UAT layer: remove or replace after head approval.
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "k9f0a1b2c3d4"
down_revision: str | None = "j8e9f0a1b2c3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("public_sessions", sa.Column("uat_name", sa.String(length=120), nullable=True))
    op.add_column("public_sessions", sa.Column("uat_contact", sa.String(length=200), nullable=True))
    op.add_column(
        "public_sessions", sa.Column("uat_registered_at", sa.DateTime(timezone=True), nullable=True)
    )
    op.create_table(
        "uat_transcripts",
        sa.Column("message_ref", sa.String(length=64), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("answer", sa.Text(), nullable=False),
        sa.Column("verdict", sa.String(length=16), nullable=True),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column("participant_name", sa.String(length=120), nullable=False),
        sa.Column("participant_contact", sa.String(length=200), nullable=False),
        sa.Column("confidence", sa.String(length=16), nullable=True),
        sa.Column("evidence_level", sa.String(length=32), nullable=True),
        sa.Column("sources", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column(
            "public_session_id",
            sa.UUID(),
            sa.ForeignKey("public_sessions.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("feedback_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "verdict is null or verdict in ('approved', 'disapproved')",
            name=op.f("uat_transcripts_verdict"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_uat_transcripts")),
        sa.UniqueConstraint(
            "public_session_id", "message_ref", name=op.f("uq_uat_transcript_session_message")
        ),
        sa.Index(op.f("ix_uat_transcripts_message_ref"), "message_ref"),
        sa.Index(op.f("ix_uat_transcripts_participant_name"), "participant_name"),
        sa.Index(op.f("ix_uat_transcripts_public_session_id"), "public_session_id"),
        sa.Index(op.f("ix_uat_transcripts_created_at"), "created_at"),
    )


def downgrade() -> None:
    op.drop_table("uat_transcripts")
    op.drop_column("public_sessions", "uat_registered_at")
    op.drop_column("public_sessions", "uat_contact")
    op.drop_column("public_sessions", "uat_name")
