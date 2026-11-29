"""Port for enqueueing ingestion work from framework-facing adapters."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from rag.domain.enums import JobStep


class ProcessingQueue(Protocol):
    """Dispatch one processing step for a document version."""

    def enqueue(self, version_id: UUID, step: JobStep) -> None:
        """Queue `run_step(version_id, step)` exactly once."""
        ...
