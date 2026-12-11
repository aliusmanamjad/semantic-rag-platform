"""Unit coverage for the inline processing queue."""

from __future__ import annotations

import threading
import uuid

import pytest

from app.services.inline_processing import InlineProcessingQueue
from rag.domain.enums import JobStep
from rag.domain.errors import ProcessingError


class StubRunner:
    def __init__(self, done: threading.Event, *, fail_first: bool = False) -> None:
        self.calls: list[tuple[uuid.UUID, JobStep]] = []
        self.disposed = False
        self._done = done
        self._fail_first = fail_first

    def run_step(self, version_id: uuid.UUID, step: JobStep) -> None:
        self.calls.append((version_id, step))
        if self._fail_first and len(self.calls) == 1:
            raise ProcessingError("Simulated permanent failure.")
        self._done.set()

    def dispose(self) -> None:
        self.disposed = True


def test_queue_runs_steps_and_disposes() -> None:
    done = threading.Event()
    runner = StubRunner(done)
    queue = InlineProcessingQueue(lambda: runner, join_timeout_sec=5)
    version_id = uuid.uuid4()
    queue.enqueue(version_id, JobStep.VALIDATE)
    assert done.wait(5)
    queue.shutdown()
    assert runner.calls == [(version_id, JobStep.VALIDATE)]
    assert runner.disposed


def test_queue_continues_after_a_failed_step() -> None:
    done = threading.Event()
    runner = StubRunner(done, fail_first=True)
    queue = InlineProcessingQueue(lambda: runner, join_timeout_sec=5)
    queue.enqueue(uuid.uuid4(), JobStep.VALIDATE)
    queue.enqueue(uuid.uuid4(), JobStep.EXTRACT)
    assert done.wait(5)
    queue.shutdown()
    assert [step for _version, step in runner.calls] == [JobStep.VALIDATE, JobStep.EXTRACT]


def test_queue_rejects_work_after_shutdown() -> None:
    queue = InlineProcessingQueue(lambda: StubRunner(threading.Event()), join_timeout_sec=5)
    queue.shutdown()
    with pytest.raises(ProcessingError):
        queue.enqueue(uuid.uuid4(), JobStep.VALIDATE)
