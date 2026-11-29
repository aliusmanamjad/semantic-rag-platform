from __future__ import annotations

import logging
from typing import Final

import httpx
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.schemas.ops import ReadinessResponse

logger = logging.getLogger(__name__)

OK: Final = "ok"
UNAVAILABLE: Final = "unavailable"


class ReadinessService:
    """Run independent dependency checks without retaining a DB session."""

    def __init__(
        self,
        settings: Settings,
        session_factory: sessionmaker[Session],
        redis_client: Redis,
        http_client: httpx.Client,
    ) -> None:
        self._settings = settings
        self._session_factory = session_factory
        self._redis = redis_client
        self._http = http_client

    def check(self) -> ReadinessResponse:
        checks = {
            "database": self._check_database(),
            "redis": self._check_redis(),
            "embedding_dimension": self._check_embedding_dimension(),
            "llm": self._check_llm(),
        }
        status = "ready" if all(value == OK for value in checks.values()) else "unavailable"
        return ReadinessResponse(status=status, checks=checks)

    def _check_database(self) -> str:
        try:
            with self._session_factory() as session:
                session.execute(text("SELECT 1"))
        except SQLAlchemyError:
            logger.warning("Database readiness check failed")
            return UNAVAILABLE
        return OK

    def _check_redis(self) -> str:
        try:
            if not self._redis.ping():
                return UNAVAILABLE
        except RedisError:
            logger.warning("Redis readiness check failed")
            return UNAVAILABLE
        return OK

    def _check_embedding_dimension(self) -> str:
        statement = text(
            "SELECT atttypmod FROM pg_attribute "
            "WHERE attrelid = to_regclass('chunk_embeddings') AND attname = 'embedding'"
        )
        try:
            with self._session_factory() as session:
                typmod = session.execute(statement).scalar_one_or_none()
        except SQLAlchemyError:
            logger.warning("Embedding dimension readiness check failed")
            return UNAVAILABLE
        if typmod is None or int(typmod) != self._settings.embedding_dim:
            logger.warning(
                "Embedding dimension mismatch",
                extra={"configured_dim": self._settings.embedding_dim, "column_dim": typmod},
            )
            return UNAVAILABLE
        return OK

    def _check_llm(self) -> str:
        headers: dict[str, str] = {}
        if self._settings.llm_api_key:
            headers["Authorization"] = f"Bearer {self._settings.llm_api_key}"
        try:
            response = self._http.get(self._settings.llm_models_url, headers=headers)
        except httpx.HTTPError:
            logger.warning("LLM readiness check failed")
            return UNAVAILABLE
        if response.status_code >= 400:
            logger.warning(
                "LLM readiness returned an error", extra={"status": response.status_code}
            )
            return UNAVAILABLE
        return OK
