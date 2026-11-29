from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import PasswordManager, TokenManager, hash_token, new_opaque_token
from app.db.enums import UserRole
from app.db.models.auth import RefreshToken, User
from app.schemas.auth import LoginRequest, RegisterRequest, UserRead
from app.services.audit import AuditService
from rag.domain.errors import UnauthorizedError, ValidationError


@dataclass(frozen=True)
class IssuedSession:
    user: UserRead
    access_token: str
    refresh_token: str


class AuthService:
    """User registration, login, token validation and revocation."""

    def __init__(
        self,
        settings: Settings,
        session: Session,
        passwords: PasswordManager,
        tokens: TokenManager,
    ) -> None:
        self._settings = settings
        self._session = session
        self._passwords = passwords
        self._tokens = tokens
        self._audit = AuditService(session)

    def register(self, payload: RegisterRequest) -> IssuedSession:
        email = payload.email.lower()
        if self._find_user(email) is not None:
            raise ValidationError("Registration could not be completed.")
        user = User(
            email=email,
            password_hash=self._passwords.hash(payload.password),
            role=UserRole.USER,
            is_active=True,
        )
        self._session.add(user)
        self._session.flush()
        self._audit.record("USER_REGISTERED", target_type="user", target_id=user.id)
        try:
            session = self._issue_session(user)
            self._session.commit()
        except IntegrityError as exc:
            self._session.rollback()
            raise ValidationError("Registration could not be completed.") from exc
        return IssuedSession(
            user=UserRead.model_validate(user),
            access_token=session[0],
            refresh_token=session[1],
        )

    def login(self, payload: LoginRequest) -> IssuedSession:
        user = self._find_user(payload.email.lower())
        if user is None or not user.is_active:
            raise UnauthorizedError("Invalid email or password.")
        if not self._passwords.verify(user.password_hash, payload.password):
            raise UnauthorizedError("Invalid email or password.")
        access_token, refresh_token = self._issue_session(user)
        self._audit.record(
            "USER_LOGGED_IN", target_type="user", target_id=user.id, actor_user_id=user.id
        )
        self._session.commit()
        return IssuedSession(
            user=UserRead.model_validate(user),
            access_token=access_token,
            refresh_token=refresh_token,
        )

    def user_by_access_token(self, token: str | None) -> User | None:
        if token is None:
            return None
        user_id = self._tokens.decode_access(token)
        if user_id is None:
            return None
        return self._session.scalar(
            select(User).where(User.id == user_id, User.is_active.is_(True))
        )

    def refresh(self, refresh_token: str | None) -> IssuedSession:
        """Rotate a refresh token, revoking the whole family on reuse."""
        if refresh_token is None:
            raise UnauthorizedError("Authentication is required.")
        token_hash = hash_token(refresh_token)
        record = self._session.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash).with_for_update()
        )
        if record is None:
            raise UnauthorizedError("Authentication is required.")

        now = datetime.now(UTC)
        if record.revoked_at is not None:
            self._revoke_family(record.family_id, now)
            self._audit.record(
                "REFRESH_REUSE_DETECTED",
                target_type="user",
                target_id=record.user_id,
                actor_user_id=record.user_id,
            )
            self._session.commit()
            raise UnauthorizedError("Authentication is required.")
        if record.expires_at <= now:
            record.revoked_at = now
            self._session.commit()
            raise UnauthorizedError("Authentication is required.")

        user = self._session.get(User, record.user_id)
        if user is None or not user.is_active:
            self._revoke_family(record.family_id, now)
            self._session.commit()
            raise UnauthorizedError("Authentication is required.")

        record.revoked_at = now
        rotated_token = new_opaque_token()
        self._session.add(
            RefreshToken(
                user_id=record.user_id,
                token_hash=hash_token(rotated_token),
                family_id=record.family_id,
                expires_at=now + timedelta(days=self._settings.refresh_token_ttl_days),
            )
        )
        access_token, _ = self._tokens.issue_access(user.id)
        self._audit.record(
            "USER_REFRESHED",
            target_type="user",
            target_id=user.id,
            actor_user_id=user.id,
        )
        self._session.commit()
        return IssuedSession(
            user=UserRead.model_validate(user),
            access_token=access_token,
            refresh_token=rotated_token,
        )

    def logout(self, refresh_token: str | None) -> None:
        if refresh_token is None:
            return
        token_hash = hash_token(refresh_token)
        record = self._session.scalar(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
        if record is None or record.revoked_at is not None:
            return
        self._revoke_family(record.family_id, datetime.now(UTC))
        self._audit.record(
            "USER_LOGGED_OUT",
            target_type="user",
            target_id=record.user_id,
            actor_user_id=record.user_id,
        )
        self._session.commit()

    def _revoke_family(self, family_id: uuid.UUID, now: datetime) -> None:
        self._session.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )

    def _issue_session(self, user: User) -> tuple[str, str]:
        access_token, _ = self._tokens.issue_access(user.id)
        refresh_token = new_opaque_token()
        self._session.add(
            RefreshToken(
                user_id=user.id,
                token_hash=hash_token(refresh_token),
                family_id=uuid.uuid4(),
                expires_at=datetime.now(UTC)
                + timedelta(days=self._settings.refresh_token_ttl_days),
            )
        )
        return access_token, refresh_token

    def _find_user(self, email: str) -> User | None:
        return self._session.scalar(select(User).where(func.lower(User.email) == email))
