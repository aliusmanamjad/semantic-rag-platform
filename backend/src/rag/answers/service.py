"""Framework-free grounded answer generation with citation validation."""

from __future__ import annotations

import re
import uuid
from collections.abc import Iterator, Sequence
from string import Template

from rag.answers.citation_filter import CitationFilter, normalize_citations
from rag.answers.confidence import confidence_level
from rag.answers.grounding import verify_answer
from rag.domain.answer import (
    AnswerConfig,
    AnswerSource,
    ChatTurn,
    ConfidenceLevel,
    EvidenceLevel,
    RagAnswer,
    RagEvent,
    RagEventType,
)
from rag.domain.errors import ValidationError
from rag.domain.llm import LlmConfig, LlmMessage
from rag.domain.retrieval import RetrievedChunk
from rag.ports.llm import LlmProvider

_CITATION = re.compile(r"\[([0-9a-fA-F-]{36})\]")


class AnswerService:
    """Turn retrieved chunks and chat history into a validated streamed answer."""

    def __init__(self, config: AnswerConfig, provider: LlmProvider, llm: LlmConfig) -> None:
        self._config = config
        self._provider = provider
        self._llm = llm
        self._validate()

    def standalone_question(self, question: str, history: Sequence[ChatTurn]) -> str:
        """Rewrite a follow-up using trusted history only when configured."""
        if not self._config.rewrite_enabled or not history:
            return question
        prompt = Template(self._config.rewrite_prompt).substitute(
            history=self._history(history), question=question
        )
        messages = (
            LlmMessage(role="system", content=prompt),
            LlmMessage(role="user", content=question),
        )
        rewritten = "".join(self._provider.stream(messages, self._llm)).strip()
        return rewritten or question

    def answer(
        self,
        question: str,
        chunks: Sequence[RetrievedChunk],
        history: Sequence[ChatTurn],
        retrieval_meta: dict[str, object] | None = None,
    ) -> RagAnswer:
        """Return the final answer without exposing an SSE stream."""
        final: RagAnswer | None = None
        for event in self.stream(question, chunks, history, retrieval_meta):
            if event.type is RagEventType.DONE:
                final = event.answer
        if final is None:
            raise ValidationError("The answer stream did not complete.")
        return final

    def stream(
        self,
        question: str,
        chunks: Sequence[RetrievedChunk],
        history: Sequence[ChatTurn],
        retrieval_meta: dict[str, object] | None = None,
    ) -> Iterator[RagEvent]:
        """Yield sources, tokens and one final validated answer event."""
        sources = _sources(chunks)
        meta = dict(retrieval_meta or {})
        if not chunks:
            answer = RagAnswer(
                answer=self._config.no_answer_prompt.strip(),
                sources=(),
                evidence_level=EvidenceLevel.NO_EVIDENCE,
                confidence=ConfidenceLevel.LOW,
                retrieval_meta=meta,
            )
            yield RagEvent(type=RagEventType.SOURCES, sources=())
            yield RagEvent(type=RagEventType.DONE, answer=answer)
            return
        yield RagEvent(type=RagEventType.SOURCES, sources=sources)
        citation_filter = CitationFilter(frozenset(source.chunk_id for source in sources))
        raw_parts: list[str] = []
        for delta in self._answer_deltas(question, chunks, history):
            raw_parts.append(delta)
            for safe in citation_filter.push(delta):
                yield RagEvent(type=RagEventType.TOKEN, delta=safe)
        for safe in citation_filter.flush():
            yield RagEvent(type=RagEventType.TOKEN, delta=safe)
        raw = "".join(raw_parts)
        evidence = {chunk.chunk_id: chunk.text for chunk in chunks}
        answer, invalid = _validated_answer(
            raw,
            sources,
            meta,
            evidence,
            strict=self._config.strict_citations,
            support_threshold=self._config.citation_support_threshold,
            no_answer=self._config.no_answer_prompt.strip(),
        )
        yield RagEvent(type=RagEventType.DONE, answer=answer)
        _ = invalid

    def _answer_deltas(
        self, question: str, chunks: Sequence[RetrievedChunk], history: Sequence[ChatTurn]
    ) -> Iterator[str]:
        """Draft, then run a bounded self-review loop before emitting the final answer."""
        if not self._config.critique_enabled:
            return self._provider.stream(self._messages(question, chunks, history), self._llm)
        draft = "".join(self._provider.stream(self._messages(question, chunks, history), self._llm))
        reviewed = draft
        for _ in range(self._config.review_max_loops):
            reviewed = "".join(
                self._provider.stream(
                    self._revision_messages(question, chunks, history, reviewed), self._llm
                )
            ).strip() or reviewed
        # Emit the reviewed answer without starting another LLM stream.
        return iter([reviewed])

    def _revision_messages(
        self,
        question: str,
        chunks: Sequence[RetrievedChunk],
        history: Sequence[ChatTurn],
        draft: str,
    ) -> tuple[LlmMessage, LlmMessage]:
        prompt = Template(self._config.critique_prompt).substitute(
            history=self._history(history), evidence=self._evidence(chunks), draft=draft
        )
        return (
            LlmMessage(role="system", content=prompt),
            LlmMessage(role="user", content=question),
        )

    def _messages(
        self, question: str, chunks: Sequence[RetrievedChunk], history: Sequence[ChatTurn]
    ) -> tuple[LlmMessage, LlmMessage]:
        prompt = Template(self._config.answer_prompt).substitute(
            history=self._history(history), evidence=self._evidence(chunks)
        )
        return (
            LlmMessage(role="system", content=prompt),
            LlmMessage(role="user", content=question),
        )

    def _history(self, history: Sequence[ChatTurn]) -> str:
        turns = history[-self._config.history_turns :] if self._config.history_turns else ()
        return "\n".join(f"{turn.role.value}: {turn.content}" for turn in turns)

    def _evidence(self, chunks: Sequence[RetrievedChunk]) -> str:
        lines: list[str] = []
        used = 0
        for chunk in chunks:
            line = f"[{chunk.chunk_id}] page {chunk.page} score {chunk.score:.3f}: {chunk.text}\n"
            if used + len(line) > self._config.context_max_chars:
                break
            lines.append(line)
            used += len(line)
        return "".join(lines)

    def _validate(self) -> None:
        if self._config.context_max_chars <= 0 or self._config.history_turns < 0:
            raise ValidationError("Answer context and history limits are invalid.")
        if self._config.critique_enabled and not self._config.critique_prompt.strip():
            raise ValidationError("The critique prompt is not configured.")
        if self._llm.max_tokens <= 0 or not self._llm.model_id:
            raise ValidationError("The LLM is not configured.")


def _sources(chunks: Sequence[RetrievedChunk]) -> tuple[AnswerSource, ...]:
    return tuple(
        AnswerSource(
            document_name=chunk.document_name,
            page=chunk.page,
            chunk_id=chunk.chunk_id,
            score=chunk.score,
        )
        for chunk in chunks
    )


def _validated_answer(
    raw: str,
    sources: tuple[AnswerSource, ...],
    meta: dict[str, object],
    evidence: dict[uuid.UUID, str],
    *,
    strict: bool,
    support_threshold: float,
    no_answer: str,
) -> tuple[RagAnswer, bool]:
    allowed = {source.chunk_id for source in sources}
    cited: set[uuid.UUID] = set()
    invalid = False

    def replace(match: re.Match[str]) -> str:
        nonlocal invalid
        try:
            chunk_id = uuid.UUID(match.group(1))
        except ValueError:
            invalid = True
            return ""
        if chunk_id not in allowed:
            invalid = True
            return ""
        cited.add(chunk_id)
        return match.group(0)

    cleaned = _CITATION.sub(replace, normalize_citations(raw)).strip()
    report = verify_answer(cleaned, evidence, support_threshold=support_threshold)
    meta = {
        **meta,
        "sentences": len(report.checks),
        "uncited_sentences": len(report.uncited),
        "weakly_supported_sentences": len(report.weakly_supported),
    }
    if strict and report.uncited and any(check.cited for check in report.checks):
        # Hard guardrail: a sentence without any valid citation is removed,
        # keeping headings, list markers and line layout of what remains.
        # Cited but paraphrased sentences are kept and downgrade the evidence
        # level instead of discarding a possibly correct answer.
        kept = report.retained.strip()
        if kept:
            cleaned = kept
        # Related evidence exists and the model answered: never replace the
        # whole answer with the uncertainty text. It stays visible as
        # UNCERTAIN; only an empty answer falls back to the no-answer text.
    if not cleaned:
        return (
            RagAnswer(
                answer=no_answer,
                sources=sources,
                evidence_level=EvidenceLevel.UNCERTAIN,
                confidence=ConfidenceLevel.LOW,
                retrieval_meta=meta,
            ),
            invalid,
        )
    if cleaned.strip() == no_answer.strip():
        # The model gave up although evidence exists: answer vaguely by
        # quoting the closest passage instead of refusing outright.
        hedged = _hedged_excerpt(sources[0], evidence) if sources else None
        if hedged is not None:
            meta = {**meta, "fallback": "extractive"}
            return (
                RagAnswer(
                    answer=hedged,
                    sources=sources,
                    evidence_level=EvidenceLevel.UNCERTAIN,
                    confidence=ConfidenceLevel.LOW,
                    retrieval_meta=meta,
                ),
                invalid,
            )
    grounded = (
        bool(cited)
        and not invalid
        and not report.uncited
        and not report.weakly_supported
        and not report.needs_citation
    )
    level = EvidenceLevel.GROUNDED if grounded else EvidenceLevel.UNCERTAIN
    return (
        RagAnswer(
            answer=cleaned,
            sources=sources,
            evidence_level=level,
            confidence=confidence_level(report, evidence_level=level),
            retrieval_meta=meta,
        ),
        invalid,
    )


def _hedged_excerpt(source: AnswerSource, evidence: dict[uuid.UUID, str]) -> str | None:
    """Quote the closest evidence passage when the model cannot commit."""
    text = " ".join(evidence.get(source.chunk_id, "").split())
    if not text:
        return None
    excerpt = text[:280].rsplit(" ", 1)[0] if len(text) > 280 else text
    return (
        "I could not find a direct statement for that, but the closest passage in the "
        f'documents says: "{excerpt}" [{source.chunk_id}]'
    )


__all__ = ["AnswerService"]
