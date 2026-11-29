from __future__ import annotations

from collections.abc import Iterator

from fastapi import Request
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings


def create_db_engine(settings: Settings) -> Engine:
    """Create the process engine; disposal is owned by the application lifespan."""
    return create_engine(
        settings.database_url,
        pool_pre_ping=True,
        future=True,
        connect_args={"connect_timeout": settings.postgres_connect_timeout_sec},
    )


def create_session_factory(engine: Engine) -> sessionmaker[Session]:
    """Create a request/task-scoped session factory."""
    return sessionmaker(bind=engine, expire_on_commit=False, autoflush=False, class_=Session)


def get_session(request: Request) -> Iterator[Session]:
    """Yield one database session per request."""
    factory: sessionmaker[Session] = request.app.state.session_factory
    with factory() as session:
        yield session
