"""Password, JWT and opaque-token primitives. No framework dependencies."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError

from app.core.config import Settings


class PasswordManager:
    """argon2id hashing with generic verification failures."""

    def __init__(self, settings: Settings) -> None:
        self._hasher = PasswordHasher(
            time_cost=settings.password_hash_time_cost,
            memory_cost=settings.password_hash_memory_cost_kib,
            parallelism=settings.password_hash_parallelism,
            type=Type.ID,
        )

    def hash(self, password: str) -> str:
        return self._hasher.hash(password)

    def verify(self, password_hash: str, password: str) -> bool:
        try:
            return bool(self._hasher.verify(password_hash, password))
        except (InvalidHashError, VerificationError):
            return False


class TokenManager:
    """Issue and validate JWT access tokens and opaque refresh tokens."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def issue_access(self, user_id: uuid.UUID) -> tuple[str, datetime]:
        expires_at = datetime.now(UTC) + timedelta(minutes=self._settings.access_token_ttl_min)
        payload = {
            "sub": str(user_id),
            "aud": self._settings.jwt_audience,
            "iss": self._settings.jwt_issuer,
            "iat": datetime.now(UTC),
            "exp": expires_at,
        }
        token = jwt.encode(payload, self._settings.jwt_secret, algorithm="HS256")
        return token, expires_at

    def decode_access(self, token: str) -> uuid.UUID | None:
        try:
            payload = jwt.decode(
                token,
                self._settings.jwt_secret,
                algorithms=["HS256"],
                audience=self._settings.jwt_audience,
                issuer=self._settings.jwt_issuer,
            )
            return uuid.UUID(str(payload["sub"]))
        except (jwt.PyJWTError, ValueError, KeyError):
            return None


def new_opaque_token() -> str:
    """Return a high-entropy token suitable for hashing at rest."""
    return secrets.token_urlsafe(32)


def hash_token(token: str) -> str:
    """Hash a bearer token before persistence or comparison."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def tokens_equal(left: str, right: str) -> bool:
    """Compare token hashes without timing leaks."""
    return hmac.compare_digest(left, right)
