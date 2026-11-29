from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.db.models.audit import AuditLog


class AuditService:
    """Append-only audit events written in the caller's transaction."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def record(
        self,
        action: str,
        *,
        target_type: str,
        target_id: uuid.UUID | None = None,
        actor_user_id: uuid.UUID | None = None,
        metadata: dict[str, object] | None = None,
    ) -> None:
        self._session.add(
            AuditLog(
                action=action,
                target_type=target_type,
                target_id=target_id,
                actor_user_id=actor_user_id,
                extra=metadata,
            )
        )
