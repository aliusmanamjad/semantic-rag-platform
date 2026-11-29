"""Celery tasks for B3 ingestion steps."""

from __future__ import annotations

import uuid

from app.core.config import get_settings
from app.workers.celery_app import celery_app, configure_celery
from app.workers.providers import create_processing_service
from rag.domain.enums import JobStep

configure_celery(get_settings())


@celery_app.task(name="processing.run_step", acks_late=True)
def run_step(version_id: str, step: str) -> None:
    """Execute one step; permanent failures are recorded, never retried here."""
    service = create_processing_service()
    try:
        service.run_step(uuid.UUID(version_id), JobStep(step))
    finally:
        service.dispose()
