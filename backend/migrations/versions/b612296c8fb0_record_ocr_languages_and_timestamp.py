"""record ocr languages and timestamp

Revision ID: b612296c8fb0
Revises: 798f270bec6d
Create Date: 2026-11-28 19:06:20.373106
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "b612296c8fb0"
down_revision: str | None = "798f270bec6d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Reviewed by hand: additive nullable provenance columns; no data migration.
    op.add_column(
        "page_extractions", sa.Column("ocr_languages", sa.String(length=32), nullable=True)
    )
    op.add_column(
        "page_extractions", sa.Column("ocr_at", sa.DateTime(timezone=True), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("page_extractions", "ocr_at")
    op.drop_column("page_extractions", "ocr_languages")
