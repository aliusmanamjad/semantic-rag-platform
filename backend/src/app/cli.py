"""Local administration commands; no default credentials are ever created."""

from __future__ import annotations

import argparse
import logging
from getpass import getpass

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import PasswordManager
from app.db.enums import KBAccessLevel, UserRole
from app.db.models.auth import User
from app.db.models.catalog import KnowledgeBase
from app.db.session import create_db_engine, create_session_factory
from app.services.audit import AuditService
from rag.domain.errors import ConflictError

logger = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    settings = get_settings()
    parser = argparse.ArgumentParser(prog="semantic-rag-backend")
    commands = parser.add_subparsers(dest="command", required=True)
    admin = commands.add_parser("create-admin", help="Create or promote an administrator")
    admin.add_argument("--email", required=True)
    admin.add_argument("--password", help="omit to read from a hidden prompt")
    kb = commands.add_parser("create-kb", help="Create a knowledge base")
    kb.add_argument("--name", required=True)
    kb.add_argument("--description")
    kb.add_argument(
        "--access-level",
        choices=[level.value for level in KBAccessLevel],
        default=KBAccessLevel.PRIVATE.value,
    )
    args = parser.parse_args()

    engine = create_db_engine(settings)
    try:
        with create_session_factory(engine)() as session:
            if args.command == "create-admin":
                _create_admin(session, settings, args.email, args.password)
            else:
                _create_kb(session, args.name, args.description, args.access_level)
    finally:
        engine.dispose()


def _create_admin(session: Session, settings: Settings, email: str, password: str | None) -> None:
    normalized = email.strip().lower()
    existing = session.scalar(select(User).where(func.lower(User.email) == normalized))
    secret = password or getpass("Administrator password: ")
    passwords = PasswordManager(settings)
    if len(secret) < settings.password_min_length:
        raise ConflictError("The password is too short.")
    if existing is None:
        existing = User(
            email=normalized,
            password_hash=passwords.hash(secret),
            role=UserRole.ADMIN,
            is_active=True,
        )
        session.add(existing)
    else:
        existing.role = UserRole.ADMIN
        existing.password_hash = passwords.hash(secret)
        existing.is_active = True
    AuditService(session).record("ADMIN_PROVISIONED", target_type="user", target_id=existing.id)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise ConflictError("Administrator could not be provisioned.") from exc
    logger.info("Administrator ready", extra={"user_id": str(existing.id)})


def _create_kb(session: Session, name: str, description: str | None, access_level: str) -> None:
    kb = KnowledgeBase(
        name=name.strip(), description=description, access_level=KBAccessLevel(access_level)
    )
    session.add(kb)
    AuditService(session).record("KB_CREATED", target_type="knowledge_base", target_id=kb.id)
    try:
        session.commit()
    except IntegrityError as exc:
        session.rollback()
        raise ConflictError("Knowledge base already exists.") from exc
    logger.info("Knowledge base created", extra={"kb_id": str(kb.id), "kb_name": kb.name})


if __name__ == "__main__":
    main()
