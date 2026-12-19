"""Authorization context and SQL-level knowledge-base visibility helpers."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.db.enums import STAFF_ROLES, KBAccessLevel
from app.db.models.auth import ApiClient, PublicSession, User, UserKbAccess
from app.db.models.catalog import KnowledgeBase


@dataclass(frozen=True)
class AccessContext:
    """One authenticated principal: user, public session or API client."""

    user: User | None = None
    public_session: PublicSession | None = None
    api_client: ApiClient | None = None
    allowed_kb_ids: tuple[uuid.UUID, ...] | None = None
    # Extra narrowing for a principal that already has a role-based scope
    # (for example pinning the public chatbot to specific public KBs).
    scope_kb_ids: tuple[uuid.UUID, ...] | None = None

    @property
    def is_admin(self) -> bool:
        return self.user is not None and self.user.role.value == "admin"

    @property
    def is_staff(self) -> bool:
        """Reviewers share the admin read scope but not management actions."""
        return self.user is not None and self.user.role in STAFF_ROLES


def visible_kb_ids(session: Session, context: AccessContext) -> list[uuid.UUID]:
    """Return KB IDs the principal may read; filters are applied in SQL by callers."""
    statement = select(KnowledgeBase.id)
    if context.allowed_kb_ids is not None:
        return list(context.allowed_kb_ids)
    if context.api_client is not None:
        return []
    if context.public_session is not None:
        statement = statement.where(KnowledgeBase.access_level == KBAccessLevel.PUBLIC)
    elif context.user is None:
        return []
    elif not context.is_staff:
        # Regular users read only the KBs an administrator granted them,
        # plus intentionally public ones.
        granted = select(UserKbAccess.kb_id).where(UserKbAccess.user_id == context.user.id)
        statement = statement.where(
            or_(
                KnowledgeBase.id.in_(granted),
                KnowledgeBase.access_level == KBAccessLevel.PUBLIC,
            )
        )
    if context.scope_kb_ids is not None:
        statement = statement.where(KnowledgeBase.id.in_(context.scope_kb_ids))
    return list(session.scalars(statement).all())


__all__ = ["AccessContext", "visible_kb_ids"]
