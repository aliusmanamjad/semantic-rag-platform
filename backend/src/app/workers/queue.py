"""Celery adapter for the processing queue port."""

from __future__ import annotations

import uuid

from app.core.config import Settings
from app.workers.celery_app import configure_celery
from rag.domain.enums import JobStep


class CeleryProcessingQueue:
    """Publish one durable processing-step task."""

    def __init__(self, settings: Settings) -> None:
        self._app = configure_celery(settings)

    def enqueue(self, version_id: uuid.UUID, step: JobStep) -> None:
        self._app.send_task(
            "processing.run_step",
            args=[str(version_id), step.value],
            queue="processing",
        )
