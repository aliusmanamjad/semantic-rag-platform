"""Admin-managed API clients with hashed keys and explicit KB grants."""

from __future__ import annotations

import hmac
import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_token, new_opaque_token
from app.db.models.auth import ApiClient, ApiClientKb
from app.db.models.catalog import KnowledgeBase
from app.schemas.chat import ApiClientRead, ApiClientWithKey, ApiClientWrite
from app.services.access import AccessContext
from app.services.audit import AuditService
from rag.domain.errors import NotFoundError, UnauthorizedError, ValidationError


class ApiClientService:
    """Create, list, revoke and authenticate request-scoped API clients."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._audit = AuditService(session)

    def create(self, payload: ApiClientWrite, actor_id: uuid.UUID) -> ApiClientWithKey:
        kb_ids = tuple(dict.fromkeys(payload.kb_ids))
        if not self._known_kbs(kb_ids):
            raise ValidationError("Every granted knowledge base must exist.")
        key = new_opaque_token()
        client = ApiClient(name=payload.name.strip(), key_hash=hash_token(key))
        self._session.add(client)
        self._session.flush()
        self._session.add_all(ApiClientKb(api_client_id=client.id, kb_id=kb_id) for kb_id in kb_ids)
        self._audit.record(
            "API_CLIENT_CREATED",
            target_type="api_client",
            target_id=client.id,
            actor_user_id=actor_id,
        )
        self._session.commit()
        return ApiClientWithKey(
            id=client.id,
            name=client.name,
            kb_ids=list(kb_ids),
            created_at=client.created_at,
            revoked_at=client.revoked_at,
            key=key,
        )

    def list(self) -> list[ApiClientRead]:
        clients = self._session.scalars(select(ApiClient).order_by(ApiClient.name)).all()
        return [self._read(client, self._grants(client.id)) for client in clients]

    def revoke(self, client_id: uuid.UUID, actor_id: uuid.UUID) -> None:
        client = self._session.get(ApiClient, client_id)
        if client is None:
            raise NotFoundError("API client not found.")
        client.revoked_at = datetime.now(UTC)
        self._audit.record(
            "API_CLIENT_REVOKED",
            target_type="api_client",
            target_id=client_id,
            actor_user_id=actor_id,
        )
        self._session.commit()

    def authenticate(self, key: str | None) -> AccessContext:
        """Resolve a live API key into an explicit, SQL-enforced KB allow-list."""
        if not key:
            raise UnauthorizedError("An API key is required.")
        digest = hash_token(key)
        client = self._session.scalar(
            select(ApiClient).where(ApiClient.key_hash == digest, ApiClient.revoked_at.is_(None))
        )
        if client is None or not hmac.compare_digest(client.key_hash, digest):
            raise UnauthorizedError("The API key is invalid.")
        return AccessContext(api_client=client, allowed_kb_ids=self._grants(client.id))

    def _known_kbs(self, kb_ids: tuple[uuid.UUID, ...]) -> bool:
        found = set(
            self._session.scalars(
                select(KnowledgeBase.id).where(KnowledgeBase.id.in_(kb_ids))
            ).all()
        )
        return found == set(kb_ids)

    def _grants(self, client_id: uuid.UUID) -> tuple[uuid.UUID, ...]:
        rows = self._session.scalars(
            select(ApiClientKb.kb_id).where(ApiClientKb.api_client_id == client_id)
        ).all()
        return tuple(rows)

    def _read(self, client: ApiClient, kb_ids: tuple[uuid.UUID, ...]) -> ApiClientRead:
        return ApiClientRead(
            id=client.id,
            name=client.name,
            created_at=client.created_at,
            revoked_at=client.revoked_at,
            kb_ids=list(kb_ids),
        )


__all__ = ["ApiClientService"]
