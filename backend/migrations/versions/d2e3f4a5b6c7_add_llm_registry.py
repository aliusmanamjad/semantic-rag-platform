"""add LLM model registry and role/KB assignments

Revision ID: d2e3f4a5b6c7
Revises: c1d2e3f4a5b6
Create Date: 2026-12-18 12:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "d2e3f4a5b6c7"
down_revision: str | None = "c1d2e3f4a5b6"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Reviewed by hand: admins register OpenAI-compatible endpoints and bind
    # them to a role, optionally narrowed to one knowledge base.
    op.create_table(
        "llm_models",
        sa.Column("label", sa.String(length=120), nullable=False),
        sa.Column("kind", sa.String(length=16), nullable=False),
        sa.Column("base_url", sa.String(length=300), nullable=False),
        sa.Column("model", sa.String(length=160), nullable=False),
        sa.Column("api_key", sa.Text(), nullable=True),
        sa.Column(
            "created_by",
            sa.UUID(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("id", sa.UUID(), nullable=False),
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
        sa.CheckConstraint("kind in ('local', 'cloud')", name=op.f("llm_models_kind")),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_llm_models")),
        sa.UniqueConstraint("label", name=op.f("uq_llm_models_label")),
        sa.Index(op.f("ix_llm_models_created_by"), "created_by"),
    )
    op.create_table(
        "llm_assignments",
        sa.Column(
            "llm_model_id",
            sa.UUID(),
            sa.ForeignKey("llm_models.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("role", sa.String(length=16), nullable=False),
        sa.Column(
            "kb_id",
            sa.UUID(),
            sa.ForeignKey("knowledge_bases.id", ondelete="CASCADE"),
            nullable=True,
        ),
        sa.Column(
            "updated_by",
            sa.UUID(),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("id", sa.UUID(), nullable=False),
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
        sa.CheckConstraint(
            "role in ('admin', 'reviewer', 'user', 'public', 'api')",
            name=op.f("llm_assignments_role"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_llm_assignments")),
        sa.Index(op.f("ix_llm_assignments_llm_model_id"), "llm_model_id"),
        sa.Index(op.f("ix_llm_assignments_kb_id"), "kb_id"),
        sa.Index(op.f("ix_llm_assignments_updated_by"), "updated_by"),
        sa.Index(
            "uq_llm_assignments_role_kb",
            "role",
            "kb_id",
            unique=True,
            postgresql_where=sa.text("kb_id IS NOT NULL"),
        ),
        sa.Index(
            "uq_llm_assignments_role_global",
            "role",
            unique=True,
            postgresql_where=sa.text("kb_id IS NULL"),
        ),
    )


def downgrade() -> None:
    op.drop_table("llm_assignments")
    op.drop_table("llm_models")
