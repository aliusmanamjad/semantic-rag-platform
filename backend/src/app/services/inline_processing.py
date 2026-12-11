"""In-process processing queue for single-node deployments and local runs.

Celery remains the default. ``PROCESSING_MODE=inline`` starts one dedicated
thread that drains steps in order, so an upload or website ingest reaches
``INDEXED`` without a separate worker process.
"""

from __future__ import annotations

import logging
import queue
import threading
import uuid
from collections.abc import Callable
from typing import Protocol

from rag.domain.enums import JobStep
from rag.domain.errors import ProcessingError

logger = logging.getLogger(__name__)

_Item = tuple[uuid.UUID, JobStep] | None


class StepRunner(Protocol):
    """The slice of ProcessingService the queue needs."""

    def run_step(self, version_id: uuid.UUID, step: JobStep) -> None: ...

    def dispose(self) -> None: ...


class InlineProcessingQueue:
    """Run each enqueued step on one background thread, in order."""

    def __init__(
        self,
        build_service: Callable[[], StepRunner],
        *,
        join_timeout_sec: float = 30.0,
    ) -> None:
        self._build_service = build_service
        self._join_timeout = join_timeout_sec
        self._items: queue.Queue[_Item] = queue.Queue()
        self._closed = threading.Event()
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None

    def enqueue(self, version_id: uuid.UUID, step: JobStep) -> None:
        if self._closed.is_set():
            raise ProcessingError("Inline processing is shutting down.")
        with self._lock:
            if self._thread is None:
                self._thread = threading.Thread(
                    target=self._run, name="inline-processing", daemon=True
                )
                self._thread.start()
        self._items.put((version_id, step))

    def shutdown(self) -> None:
        """Stop accepting work and drain the current step before joining."""
        if self._closed.is_set():
            return
        self._closed.set()
        with self._lock:
            thread = self._thread
        if thread is None:
            return
        self._items.put(None)
        thread.join(timeout=self._join_timeout)

    def _run(self) -> None:
        service: StepRunner | None = None
        try:
            service = self._build_service()
            while (item := self._items.get()) is not None:
                version_id, step = item
                try:
                    service.run_step(version_id, step)
                except ProcessingError:
                    logger.warning(
                        "Inline processing step failed",
                        extra={"version_id": str(version_id), "step": step.value},
                    )
                except Exception:
                    logger.exception(
                        "Unexpected inline processing failure",
                        extra={"version_id": str(version_id), "step": step.value},
                    )
        finally:
            if service is not None:
                service.dispose()


__all__ = ["InlineProcessingQueue", "StepRunner"]
