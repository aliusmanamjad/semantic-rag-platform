"""Composition root for worker-owned processing providers."""

from __future__ import annotations

from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings, get_settings
from app.db.session import create_db_engine, create_session_factory
from app.services.embedding_provider import create_embedding_provider
from app.services.processing import ProcessingService
from app.workers.queue import CeleryProcessingQueue
from rag.extraction import PyMuPdfExtractor
from rag.ocr import OcrmypdfEngine
from rag.ports import OcrEngine, PdfExtractor


def create_extractor() -> PdfExtractor:
    return PyMuPdfExtractor()


def create_ocr_engine(settings: Settings) -> OcrEngine:
    return OcrmypdfEngine(
        create_extractor(),
        jobs=settings.ocr_jobs,
        timeout_sec=settings.ocr_timeout_sec,
    )


def create_processing_service(settings: Settings | None = None) -> ProcessingService:
    """Build a long-lived service for one Celery worker process."""
    resolved = settings or get_settings()
    engine = create_db_engine(resolved)
    factory: sessionmaker[Session] = create_session_factory(engine)
    return ProcessingService(
        resolved,
        factory,
        create_extractor(),
        create_ocr_engine(resolved),
        CeleryProcessingQueue(resolved),
        create_embedding_provider(resolved),
        engine,
    )
