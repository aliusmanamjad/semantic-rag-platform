"""Anonymous public-session creation and validation."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.core.security import hash_token, new_opaque_token
from app.db.models.auth import PublicSession
from app.schemas.chat import PublicSessionRead
from rag.domain.errors import NotFoundError, UnauthorizedError


class PublicSessionService:
    """Issue and validate hashed, expiring public-session cookies."""

    def __init__(self, settings: Settings, session: Session) -> None:
        self._settings = settings
        self._session = session

    def create(self, ip_hash: str | None) -> tuple[str, PublicSessionRead]:
        if not self._settings.public_chat_enabled:
            raise NotFoundError("Public chat is disabled.")
        token = new_opaque_token()
        record = PublicSession(
            token_hash=hash_token(token),
            expires_at=datetime.now(UTC) + timedelta(hours=self._settings.public_session_ttl_hours),
            created_ip_hash=ip_hash,
        )
        self._session.add(record)
        self._session.commit()
        return token, PublicSessionRead(expires_at=record.expires_at)

    def resume(self, token: str | None) -> PublicSessionRead | None:
        """Return the live session behind an existing cookie, if any."""
        if not token:
            return None
        record = self._session.scalar(
            select(PublicSession).where(
                PublicSession.token_hash == hash_token(token),
                PublicSession.expires_at > datetime.now(UTC),
            )
        )
        return None if record is None else PublicSessionRead(expires_at=record.expires_at)

    @staticmethod
    def authenticate(factory: sessionmaker[Session], token: str | None) -> PublicSession:
        """Resolve a live session or raise a generic authentication error."""
        if not token:
            raise UnauthorizedError("A public session is required.")
        digest = hash_token(token)
        with factory() as session:
            record = session.scalar(
                select(PublicSession).where(
                    PublicSession.token_hash == digest,
                    PublicSession.expires_at > datetime.now(UTC),
                )
            )
            if record is None:
                raise UnauthorizedError("The public session is invalid.")
            session.expunge(record)
            return record


__all__ = ["PublicSessionService"]
