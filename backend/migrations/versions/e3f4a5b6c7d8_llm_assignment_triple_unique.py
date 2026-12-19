"""scope LLM assignment uniqueness to the model/role/KB triple

Revision ID: e3f4a5b6c7d8
Revises: d2e3f4a5b6c7
Create Date: 2026-12-19 09:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "e3f4a5b6c7d8"
down_revision: str | None = "d2e3f4a5b6c7"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Reviewed by hand: a KB may be assigned to several models and a model to
    # several KBs; only the exact (model, role, KB) triple must be unique.
    op.drop_index("uq_llm_assignments_role_kb", table_name="llm_assignments")
    op.drop_index("uq_llm_assignments_role_global", table_name="llm_assignments")
    op.create_index(
        "uq_llm_assignments_model_role_kb",
        "llm_assignments",
        ["llm_model_id", "role", "kb_id"],
        unique=True,
        postgresql_where=sa.text("kb_id IS NOT NULL"),
    )
    op.create_index(
        "uq_llm_assignments_model_role_global",
        "llm_assignments",
        ["llm_model_id", "role"],
        unique=True,
        postgresql_where=sa.text("kb_id IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_llm_assignments_model_role_global", table_name="llm_assignments")
    op.drop_index("uq_llm_assignments_model_role_kb", table_name="llm_assignments")
    op.create_index(
        "uq_llm_assignments_role_global",
        "llm_assignments",
        ["role"],
        unique=True,
        postgresql_where=sa.text("kb_id IS NULL"),
    )
    op.create_index(
        "uq_llm_assignments_role_kb",
        "llm_assignments",
        ["role", "kb_id"],
        unique=True,
        postgresql_where=sa.text("kb_id IS NOT NULL"),
    )
