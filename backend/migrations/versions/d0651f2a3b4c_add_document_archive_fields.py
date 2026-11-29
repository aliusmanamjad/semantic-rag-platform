"""add document archive fields

Revision ID: d0651f2a3b4c
Revises: b612296c8fb0
Create Date: 2026-11-29 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d0651f2a3b4c"
down_revision: str | None = "b612296c8fb0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Reviewed by hand: additive nullable provenance columns; originals are retained.
    op.add_column("documents", sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("documents", sa.Column("archived_by", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        op.f("fk_documents_archived_by_users"),
        "documents",
        "users",
        ["archived_by"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(op.f("ix_documents_archived_at"), "documents", ["archived_at"], unique=False)
    op.create_index(op.f("ix_documents_archived_by"), "documents", ["archived_by"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_documents_archived_by"), table_name="documents")
    op.drop_index(op.f("ix_documents_archived_at"), table_name="documents")
    op.drop_constraint(op.f("fk_documents_archived_by_users"), "documents", type_="foreignkey")
    op.drop_column("documents", "archived_by")
    op.drop_column("documents", "archived_at")
