"""make the active LLM assignment explicit and editable

Revision ID: h6c7d8e9f0a1
Revises: g5b6c7d8e9f0
Create Date: 2026-12-19 15:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "h6c7d8e9f0a1"
down_revision: str | None = "g5b6c7d8e9f0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Reviewed by hand: the newest assignment per (role, KB) stays active; the
    # rest remain listed as shadowed alternatives an admin can activate.
    op.add_column(
        "llm_assignments",
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    op.execute(
        """
        UPDATE llm_assignments AS a
        SET is_active = false
        WHERE EXISTS (
            SELECT 1 FROM llm_assignments AS newer
            WHERE newer.role = a.role
              AND newer.kb_id IS NOT DISTINCT FROM a.kb_id
              AND (newer.updated_at, newer.id) > (a.updated_at, a.id)
        )
        """
    )
    op.create_index(
        "uq_llm_assignments_active_role_kb",
        "llm_assignments",
        ["role", "kb_id"],
        unique=True,
        postgresql_where=sa.text("is_active AND kb_id IS NOT NULL"),
    )
    op.create_index(
        "uq_llm_assignments_active_role_global",
        "llm_assignments",
        ["role"],
        unique=True,
        postgresql_where=sa.text("is_active AND kb_id IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_llm_assignments_active_role_global", table_name="llm_assignments")
    op.drop_index("uq_llm_assignments_active_role_kb", table_name="llm_assignments")
    op.drop_column("llm_assignments", "is_active")
