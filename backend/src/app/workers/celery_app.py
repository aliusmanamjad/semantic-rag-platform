"""Celery application configuration shared by queues and workers."""

from __future__ import annotations

from celery import Celery

from app.core.config import Settings

celery_app = Celery("semantic_rag")


def configure_celery(settings: Settings) -> Celery:
    """Apply environment-driven broker, backend and worker limits once."""
    celery_app.conf.update(
        broker_url=settings.celery_broker_url,
        result_backend=settings.celery_result_backend,
        task_routes={"processing.run_step": {"queue": "processing"}},
        task_acks_late=True,
        worker_prefetch_multiplier=1,
        worker_max_tasks_per_child=100,
        result_expires=86_400,
    )
    return celery_app
