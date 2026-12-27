"""add UAT feedback records

Revision ID: j8e9f0a1b2c3
Revises: h6c7d8e9f0a1
Create Date: 2026-12-22 14:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "j8e9f0a1b2c3"
down_revision: str | None = "h6c7d8e9f0a1"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Reviewed by hand: question/answer snapshots survive message deletion and
    # cover public chats, which are not persisted as conversations.
    op.create_table(
        "uat_feedback",
        sa.Column("message_ref", sa.String(length=64), nullable=False),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("answer", sa.Text(), nullable=False),
        sa.Column("verdict", sa.String(length=16), nullable=False),
        sa.Column("comment", sa.Text(), nullable=True),
        sa.Column(
            "actor_user_id",
            sa.UUID(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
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
        sa.CheckConstraint(
            "verdict in ('approved', 'disapproved')", name=op.f("uat_feedback_verdict")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_uat_feedback")),
        sa.Index(op.f("ix_uat_feedback_message_ref"), "message_ref"),
        sa.Index(op.f("ix_uat_feedback_actor_user_id"), "actor_user_id"),
        sa.Index(op.f("ix_uat_feedback_public_session_id"), "public_session_id"),
    )


def downgrade() -> None:
    op.drop_table("uat_feedback")
