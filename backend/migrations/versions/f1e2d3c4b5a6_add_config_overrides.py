"""add config overrides table

Revision ID: f1e2d3c4b5a6
Revises: a098ea1c3019
Create Date: 2026-12-17 15:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f1e2d3c4b5a6"
down_revision: str | None = "a098ea1c3019"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Reviewed by hand: admin-persisted overrides for a safe subset of runtime
    # RAG configuration (chunk size, overlap, retrieval top-k).
    op.create_table(
        "config_overrides",
        sa.Column("key", sa.String(length=120), nullable=False),
        sa.Column("value", sa.Text(), nullable=False),
        sa.Column(
            "updated_by",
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
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("key", name=op.f("pk_config_overrides")),
        sa.Index(op.f("ix_config_overrides_updated_by"), "updated_by"),
    )


def downgrade() -> None:
    op.drop_index(op.f("ix_config_overrides_updated_by"), table_name="config_overrides")
    op.drop_table("config_overrides")
