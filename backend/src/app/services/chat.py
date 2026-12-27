"""Request-scoped chat orchestration: persist, retrieve, stream, persist."""

from __future__ import annotations

import logging
import time
import uuid
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, replace

from pydantic import BaseModel
from redis.exceptions import RedisError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.schemas.chat import (
    DoneEvent,
    MessageRead,
    RagQueryRequest,
    SourceRead,
    SourcesEvent,
    StreamErrorEvent,
    TokenEvent,
)
from app.services.access import AccessContext
from app.services.chat_mappers import answer_read
from app.services.conversations import ConversationService
from app.services.faq_cache import CachedAnswer, FaqService, SemanticCache
from app.services.llm_registry import LlmResolver
from app.services.public_chat import PublicChatStore
from app.services.retrieval import RetrievalService
from app.services.uat import UatService, greeting_for
from rag.domain.answer import (
    AnswerSource,
    ChatRole,
    ChatTurn,
    ConfidenceLevel,
    EvidenceLevel,
    RagAnswer,
    RagEvent,
    RagEventType,
)
from rag.domain.errors import DomainError, ValidationError
from rag.domain.retrieval import RetrievedChunk
from rag.services import create_answer_service, rewrite_followup, stream_answer
from rag.services.answer import AnswerService as RagAnswerService

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class PreparedChat:
    """Everything needed to stream one answer without holding a DB session."""

    question: str
    retrieval_question: str
    chunks: Sequence[RetrievedChunk]
    history: Sequence[ChatTurn]
    conversation_id: uuid.UUID | None
    retrieval_meta: dict[str, object]
    message_ref: str | None = None


class ChatService:
    """Own persistence and SSE framing; all grounding stays in `rag.services`."""

    def __init__(
        self,
        settings: Settings,
        factory: sessionmaker[Session],
        retrieval: RetrievalService,
        answers: RagAnswerService,
        public_history: PublicChatStore,
        resolver: LlmResolver | None = None,
        cache: SemanticCache | None = None,
    ) -> None:
        self._settings = settings
        self._factory = factory
        self._retrieval = retrieval
        self._answers = answers
        self._public_history = public_history
        self._resolver = resolver
        self._cache = cache

    def prepare(self, payload: RagQueryRequest, context: AccessContext) -> PreparedChat:
        """Persist the user turn, resolve history and retrieve grounded evidence."""
        question = payload.question.strip()
        if not question or len(question) > self._settings.chat_max_question_chars:
            raise ValidationError("The question is invalid.")
        # Temporary UAT gate: public participants register name and contact first.
        if context.public_session is not None and (
            not context.public_session.uat_name or not context.public_session.uat_contact
        ):
            raise ValidationError("Please add your name and contact before asking a question.")
        conversation_id, history = self._resolve_history(payload, context, question)
        standalone = rewrite_followup(service=self._answers, question=question, history=history)
        chunks = self._retrieval.retrieve(standalone, context)
        meta = {
            "top_k": self._settings.retrieval_top_k,
            "min_score": self._settings.retrieval_min_score,
            "evidence_count": len(chunks),
        }
        return PreparedChat(
            question, standalone, chunks, history, conversation_id, meta, payload.message_ref
        )

    def stream(self, prepared: PreparedChat, context: AccessContext) -> Iterator[str]:
        """Yield framed SSE events and persist the assistant outcome once."""
        sources: list[SourceRead] = []
        content = ""
        final: RagAnswer | None = None
        complete = True
        error_code: str | None = None
        started = time.perf_counter()
        first_token_ms: int | None = None
        try:
            events = self._events(prepared, context)
            for event in events:
                handled = self._handle(event, sources)
                if event.type is RagEventType.TOKEN:
                    if first_token_ms is None:
                        first_token_ms = round((time.perf_counter() - started) * 1000)
                    content += event.delta
                elif event.type is RagEventType.DONE and event.answer is not None:
                    final = event.answer
                    content = final.answer
                elif event.type is RagEventType.ERROR:
                    complete = False
                    error_code = event.code
                if handled is not None:
                    yield self._frame(handled)
        except GeneratorExit:
            complete = False
            error_code = "CLIENT_DISCONNECT"
            raise
        except DomainError as exc:
            complete = False
            error_code = exc.code
            yield self._frame_error(exc.code)
        except Exception:
            complete = False
            error_code = "INTERNAL_ERROR"
            logger.exception("Chat streaming failed")
            yield self._frame_error("INTERNAL_ERROR")
        finally:
            latency_ms = round((time.perf_counter() - started) * 1000)
            trace = self._trace(prepared, context, final, complete, error_code, latency_ms)
            self._persist_assistant(
                prepared,
                context,
                content,
                sources,
                final,
                complete,
                latency_ms=latency_ms,
                first_token_ms=first_token_ms,
            )
            self._after_answer(prepared, context, final, sources, trace)

    def _events(self, prepared: PreparedChat, context: AccessContext) -> Iterator[RagEvent]:
        """Serve a semantically cached answer or stream a freshly generated one."""
        # Temporary UAT personalization: address the identified participant by name.
        prefix = _greeting_prefix(context)
        cached = self._cached(prepared)
        if cached is not None:
            answer = RagAnswer(
                answer=prefix + cached.answer,
                sources=_answer_sources(cached.sources),
                evidence_level=EvidenceLevel.GROUNDED,
                confidence=ConfidenceLevel.HIGH,
                retrieval_meta={**prepared.retrieval_meta, "cache": "semantic"},
            )
            yield RagEvent(type=RagEventType.SOURCES, sources=answer.sources)
            yield RagEvent(type=RagEventType.TOKEN, delta=prefix + cached.answer)
            yield RagEvent(type=RagEventType.DONE, answer=answer)
            return
        yield from _with_greeting(
            stream_answer(
                service=self._answer_service(context, prepared.chunks),
                question=prepared.retrieval_question,
                chunks=prepared.chunks,
                history=prepared.history,
                retrieval_meta=prepared.retrieval_meta,
            ),
            prefix,
        )

    def _cached(self, prepared: PreparedChat) -> CachedAnswer | None:
        if self._cache is None:
            return None
        try:
            return self._cache.lookup(prepared.question, prepared.chunks)
        except RedisError:
            logger.warning("Semantic cache lookup failed")
            return None

    def _after_answer(
        self,
        prepared: PreparedChat,
        context: AccessContext,
        final: RagAnswer | None,
        sources: list[SourceRead],
        trace: dict[str, object] | None = None,
    ) -> None:
        """Cache grounded answers, count FAQs and record temporary UAT transcripts."""
        if final is None:
            return
        serialized = [item.model_dump() for item in sources]
        UatService(self._factory).record_turn(
            context,
            message_ref=prepared.message_ref,
            question=prepared.question,
            answer=final.answer,
            confidence=final.confidence.value,
            evidence_level=final.evidence_level.value,
            sources=serialized,
            execution_trace=trace,
        )
        if final.evidence_level is EvidenceLevel.NO_EVIDENCE:
            return
        # Never cache/store a personalized greeting (temporary UAT name).
        base_answer = final.answer
        prefix = _greeting_prefix(context)
        if prefix and base_answer.startswith(prefix):
            base_answer = base_answer[len(prefix):]
        if self._cache is not None and final.evidence_level is EvidenceLevel.GROUNDED:
            try:
                self._cache.store(prepared.question, prepared.chunks, base_answer, serialized)
            except RedisError:
                logger.warning("Semantic cache store failed")
        with self._factory() as session:
            FaqService(session, self._settings).record(prepared.question, base_answer, serialized)

    def _answer_service(
        self, context: AccessContext, chunks: Sequence[RetrievedChunk]
    ) -> RagAnswerService:
        """Use the model an administrator assigned to this role/KB, if any."""
        if self._resolver is None:
            return self._answers
        selection = self._resolver.select(context, chunks)
        if selection is None:
            return self._answers
        provider, llm_config = selection
        return create_answer_service(
            config=self._settings.answer_config, llm_config=llm_config, provider=provider
        )

    def _handle(self, event: RagEvent, sources: list[SourceRead]) -> BaseModel | None:
        if event.type is RagEventType.TOKEN:
            return TokenEvent(type="token", delta=event.delta)
        if event.type is RagEventType.SOURCES:
            sources.clear()
            sources.extend(
                SourceRead(
                    document_name=item.document_name,
                    page=item.page,
                    chunk_id=str(item.chunk_id),
                    score=item.score,
                )
                for item in event.sources
            )
            return SourcesEvent(type="sources", sources=list(sources))
        if event.type is RagEventType.DONE and event.answer is not None:
            return DoneEvent(type="done", answer=answer_read(event.answer))
        if event.type is RagEventType.ERROR:
            return StreamErrorEvent(type="error", code=event.code, message=event.message)
        return None

    def _resolve_history(
        self, payload: RagQueryRequest, context: AccessContext, question: str
    ) -> tuple[uuid.UUID | None, tuple[ChatTurn, ...]]:
        if context.user is not None:
            with self._factory() as session:
                service = ConversationService(self._settings, session)
                if payload.conversation_id is None:
                    conversation = service.create(context.user.id, service.title_for(question))
                else:
                    conversation = service.get(payload.conversation_id, context.user.id)
                history = service.history(conversation.id, context.user.id)
                service.persist_user(conversation.id, question)
                return conversation.id, history
        if context.public_session is not None:
            session_id = context.public_session.id
            history = self._public_history.history(session_id)
            self._public_history.append(session_id, ChatTurn(ChatRole.USER, question))
            return None, history
        return None, self._client_history(payload.history)

    def _client_history(self, history: Sequence[MessageRead] | None) -> tuple[ChatTurn, ...]:
        if not history:
            return ()
        limit = self._settings.chat_history_turns * 2
        selected: list[ChatTurn] = []
        used = 0
        for item in reversed(history[-limit:]):
            if item.status != "complete":
                continue
            used += len(item.content)
            if used > self._settings.chat_max_history_chars:
                break
            role = ChatRole.USER if item.role == "user" else ChatRole.ASSISTANT
            selected.append(ChatTurn(role, item.content))
        return tuple(reversed(selected))

    def _persist_assistant(
        self,
        prepared: PreparedChat,
        context: AccessContext,
        content: str,
        sources: list[SourceRead],
        final: RagAnswer | None,
        complete: bool,
        *,
        latency_ms: int | None = None,
        first_token_ms: int | None = None,
    ) -> None:
        snapshot = list(sources) if final is None else answer_read(final).sources
        if prepared.conversation_id is not None and context.user is not None:
            with self._factory() as session:
                ConversationService(self._settings, session).persist_assistant(
                    prepared.conversation_id,
                    content,
                    snapshot,
                    complete,
                    latency_ms=latency_ms,
                    first_token_ms=first_token_ms,
                )
        if context.public_session is not None and content:
            self._public_history.append(
                context.public_session.id, ChatTurn(ChatRole.ASSISTANT, content)
            )

    def _frame_error(self, code: str) -> str:
        return self._frame(
            StreamErrorEvent(
                type="error", code=code, message="The response could not be completed."
            )
        )

    def _frame(self, model: BaseModel) -> str:
        return f"data: {model.model_dump_json()}\n\n"

    def _trace(
        self,
        prepared: PreparedChat,
        context: AccessContext,
        final: RagAnswer | None,
        complete: bool,
        error_code: str | None,
        latency_ms: int,
    ) -> dict[str, object]:
        """Temporary UAT execution trace (no secrets, no raw prompts)."""
        route = "/api/v1/public/chat" if context.public_session is not None else "/api/v1/rag/chat"
        provider = getattr(self._answers, "_provider", None)
        usage = getattr(provider, "last_usage", None)
        usage_payload = None
        if usage is not None:
            usage_payload = {
                "prompt_tokens": usage.prompt_tokens,
                "completion_tokens": usage.completion_tokens,
                "total_tokens": usage.total_tokens,
            }
        llm_called = (
            final is not None and final.evidence_level is not EvidenceLevel.NO_EVIDENCE
        )
        trace: dict[str, object] = {
            "api": {
                "route": route,
                "method": "POST",
                "status": "ok" if complete and error_code is None else "error",
            },
            "result": {
                "complete": complete,
                "evidence_level": final.evidence_level.value if final else None,
                "confidence": final.confidence.value if final else None,
                "sources_count": len(final.sources) if final else 0,
            },
            "retrieval": prepared.retrieval_meta,
            "llm": {
                "called": llm_called,
                "model": getattr(provider, "model_id", None),
                "critique_enabled": self._settings.rag_critique_enabled,
                "review_max_loops": self._settings.rag_review_max_loops,
            },
            "latency_ms": latency_ms,
        }
        if error_code is not None:
            trace["error"] = {"code": error_code}
        if usage_payload is not None:
            trace["tokens"] = usage_payload
        return trace


def _greeting_prefix(context: AccessContext) -> str:
    greeting = greeting_for(context)
    return f"{greeting} " if greeting else ""


def _with_greeting(events: Iterator[RagEvent], prefix: str) -> Iterator[RagEvent]:
    """Emit the UAT greeting once and keep the DONE answer aligned with streamed tokens."""
    if not prefix:
        yield from events
        return
    for event in events:
        if event.type is RagEventType.SOURCES:
            yield event
            yield RagEvent(type=RagEventType.TOKEN, delta=prefix)
        elif event.type is RagEventType.DONE and event.answer is not None:
            yield replace(event, answer=replace(event.answer, answer=prefix + event.answer.answer))
        else:
            yield event


def _answer_sources(items: list[dict[str, object]]) -> tuple[AnswerSource, ...]:
    """Rebuild typed sources from the cached JSON payload; skip malformed rows."""
    parsed: list[AnswerSource] = []
    for item in items:
        try:
            parsed.append(
                AnswerSource(
                    document_name=str(item.get("document_name", "")),
                    page=int(item.get("page", 1)),
                    chunk_id=uuid.UUID(str(item.get("chunk_id"))),
                    score=float(item.get("score", 0.0)),
                )
            )
        except (TypeError, ValueError):
            continue
    return tuple(parsed)


__all__ = ["ChatService", "PreparedChat"]
