"""Public framework-free facade for grounded answer generation."""

from __future__ import annotations

from collections.abc import Iterator, Sequence

from rag.answers import AnswerService
from rag.domain.answer import AnswerConfig, ChatTurn, RagAnswer, RagEvent
from rag.domain.llm import LlmConfig
from rag.domain.retrieval import RetrievedChunk
from rag.ports.llm import LlmProvider


def create_answer_service(
    *, config: AnswerConfig, llm_config: LlmConfig, provider: LlmProvider
) -> AnswerService:
    """Create the answer engine with injected configuration and provider."""
    return AnswerService(config, provider, llm_config)


def rewrite_followup(*, service: AnswerService, question: str, history: Sequence[ChatTurn]) -> str:
    """Rewrite a follow-up question using the answer engine."""
    return service.standalone_question(question, history)


def stream_answer(
    *,
    service: AnswerService,
    question: str,
    chunks: Sequence[RetrievedChunk],
    history: Sequence[ChatTurn],
    retrieval_meta: dict[str, object] | None = None,
) -> Iterator[RagEvent]:
    """Stream validated answer events through the public facade."""
    yield from service.stream(question, chunks, history, retrieval_meta)


def build_answer(
    *,
    service: AnswerService,
    question: str,
    chunks: Sequence[RetrievedChunk],
    history: Sequence[ChatTurn],
    retrieval_meta: dict[str, object] | None = None,
) -> RagAnswer:
    """Build a final answer through the public facade."""
    return service.answer(question, chunks, history, retrieval_meta)


__all__ = [
    "AnswerService",
    "build_answer",
    "create_answer_service",
    "rewrite_followup",
    "stream_answer",
]
