"""add user knowledge-base access grants

Revision ID: c1d2e3f4a5b6
Revises: f1e2d3c4b5a6
Create Date: 2026-12-18 10:30:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "c1d2e3f4a5b6"
down_revision: str | None = "f1e2d3c4b5a6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Reviewed by hand: per-user knowledge-base grants replace the implicit
    # "every signed-in user sees authenticated KBs" rule for regular users.
    op.create_table(
        "user_kb_access",
        sa.Column(
            "user_id",
            sa.UUID(),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "kb_id",
            sa.UUID(),
            sa.ForeignKey("knowledge_bases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "granted_by",
            sa.UUID(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("user_id", "kb_id", name=op.f("pk_user_kb_access")),
        sa.Index(op.f("ix_user_kb_access_kb_id"), "kb_id"),
        sa.Index(op.f("ix_user_kb_access_granted_by"), "granted_by"),
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_user_kb_access_granted_by"), table_name="user_kb_access")
    op.drop_index(op.f("ix_user_kb_access_kb_id"), table_name="user_kb_access")
    op.drop_table("user_kb_access")
