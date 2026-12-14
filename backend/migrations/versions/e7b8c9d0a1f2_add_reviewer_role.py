"""add reviewer role

Revision ID: e7b8c9d0a1f2
Revises: c3d4e5f6a7b8
Create Date: 2026-12-11 00:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "e7b8c9d0a1f2"
down_revision: str | None = "c3d4e5f6a7b8"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Reviewed by hand: widen the existing VARCHAR CHECK without touching rows.
    op.drop_constraint(op.f("ck_users_userrole"), "users", type_="check")
    op.create_check_constraint(
        op.f("ck_users_userrole"),
        "users",
        "role IN ('admin', 'reviewer', 'user')",
    )


def downgrade() -> None:
    # A downgrade cannot keep reviewers authorized: demote them to ordinary
    # users before restoring the narrower constraint. This is a safe privilege
    # reduction, never a deletion of accounts.
    op.drop_constraint(op.f("ck_users_userrole"), "users", type_="check")
    op.execute("UPDATE users SET role = 'user' WHERE role = 'reviewer'")
    op.create_check_constraint(
        op.f("ck_users_userrole"),
        "users",
        "role IN ('admin', 'user')",
    )
