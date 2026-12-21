"""Local administration commands; no default credentials are ever created."""

from __future__ import annotations

import argparse
import logging
from getpass import getpass
from pathlib import Path

import httpx
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import PasswordManager
from app.db.enums import DocumentStatus, KBAccessLevel, UserRole
from app.db.models.auth import User
from app.db.models.catalog import DocumentVersion, KnowledgeBase
from app.db.models.rag import Chunk, ChunkEmbedding
from app.db.session import create_db_engine, create_session_factory
from app.services.audit import AuditService
from app.services.embedding_provider import create_embedding_provider
from app.services.vector_store import PgVectorStore, load_embeddable_chunks
from app.services.web_corpus import CrawlConfig, WebCorpusCrawler
from rag.domain.errors import ConflictError
from rag.services import iter_embedded_batches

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
    crawl = commands.add_parser("crawl-website", help="Acquire a website into the local corpus")
    crawl.add_argument("--url", required=True)
    crawl.add_argument("--max-pages", type=int, default=30)
    crawl.add_argument(
        "--download-base",
        action="append",
        default=[],
        help="Base path for filename lists found in page props (repeatable)",
    )
    crawl.add_argument("--output", help="Output directory (defaults to <data>/websites)")
    reembed = commands.add_parser(
        "reembed", help="Delete stored embeddings and rebuild them for indexed versions"
    )
    reembed.add_argument(
        "--confirm", action="store_true", help="actually delete and rebuild (default is a dry run)"
    )
    args = parser.parse_args()

    if args.command == "crawl-website":
        _crawl_website(settings, args.url, args.max_pages, args.download_base, args.output)
        return

    if args.command == "reembed":
        _reembed(settings, confirm=args.confirm)
        return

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


def _crawl_website(
    settings: Settings,
    url: str,
    max_pages: int,
    download_bases: list[str],
    output: str | None,
) -> None:
    target = Path(output) if output else settings.documents_dir.parent / "websites"
    config = CrawlConfig(max_pages=max_pages, download_bases=tuple(download_bases))
    with httpx.Client(headers={"User-Agent": "semantic-rag-corpus/1.0"}) as client:
        manifest = WebCorpusCrawler(client, target, config).crawl(url)
    logger.info(
        "Captured %s pages and %s documents into %s",
        len(manifest["pages"]),
        len(manifest["documents"]),
        target,
    )


def _reembed(settings: Settings, *, confirm: bool) -> None:
    """Delete every stored embedding and rebuild it with the configured model."""
    engine = create_db_engine(settings)
    try:
        factory = create_session_factory(engine)
        store = PgVectorStore(factory, settings)
        with factory() as session:
            version_ids = list(
                session.scalars(
                    select(DocumentVersion.id).where(
                        DocumentVersion.status == DocumentStatus.INDEXED
                    )
                ).all()
            )
            chunk_total = (
                session.scalar(
                    select(func.count()).select_from(Chunk).where(Chunk.version_id.in_(version_ids))
                )
                or 0
            )
        if not confirm:
            logger.info(
                "%s chunk(s) in %s indexed version(s) would be re-embedded with %s. "
                "Re-run with --confirm.",
                chunk_total,
                len(version_ids),
                settings.embedding_model,
            )
            return
        with factory() as session:
            session.execute(
                delete(ChunkEmbedding).where(
                    ChunkEmbedding.chunk_id.in_(
                        select(Chunk.id).where(Chunk.version_id.in_(version_ids))
                    )
                )
            )
            session.commit()
        provider = create_embedding_provider(settings)
        embedded = 0
        for version_id in version_ids:
            chunks = load_embeddable_chunks(factory, version_id)
            if not chunks:
                continue
            for batch in iter_embedded_batches(
                chunks=chunks, provider=provider, config=settings.embedding_config
            ):
                embedded += store.upsert(version_id, batch)
        logger.info("Re-embedded %s chunk(s) with %s", embedded, settings.embedding_model)
    finally:
        engine.dispose()


if __name__ == "__main__":
    main()
