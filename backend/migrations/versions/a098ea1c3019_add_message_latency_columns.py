"""add message latency columns

Revision ID: a098ea1c3019
Revises: e7b8c9d0a1f2
Create Date: 2026-12-17 14:59:51.597113
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a098ea1c3019"
down_revision: str | None = "e7b8c9d0a1f2"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("messages", sa.Column("latency_ms", sa.Integer(), nullable=True))
    op.add_column("messages", sa.Column("first_token_ms", sa.Integer(), nullable=True))


def downgrade() -> None:
    op.drop_column("messages", "first_token_ms")
    op.drop_column("messages", "latency_ms")
