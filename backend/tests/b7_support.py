"""Deterministic LLM doubles for B7 tests; never contacts a real model."""

from __future__ import annotations

from collections.abc import Iterator, Sequence

from rag.domain.errors import ServiceUnavailableError
from rag.domain.llm import LlmConfig, LlmMessage


class FakeLlmProvider:
    """Return configured answers as deterministic token chunks."""

    def __init__(self, answers: Sequence[str], *, model_id: str = "fake-model") -> None:
        self._answers = list(answers)
        self._model_id = model_id
        self.calls: list[tuple[tuple[LlmMessage, ...], LlmConfig]] = []

    @property
    def model_id(self) -> str:
        return self._model_id

    def stream(self, messages: Sequence[LlmMessage], config: LlmConfig) -> Iterator[str]:
        self.calls.append((tuple(messages), config))
        index = min(len(self.calls) - 1, len(self._answers) - 1)
        text = self._answers[index]
        for token in text.split(" "):
            yield f"{token} "


class FailingLlmProvider:
    """Fail before emitting any token, like an unreachable model endpoint."""

    model_id = "fake-model"

    def stream(self, messages: Sequence[LlmMessage], config: LlmConfig) -> Iterator[str]:
        raise ServiceUnavailableError("Injected LLM failure.")
        yield ""  # pragma: no cover - keeps this a generator
