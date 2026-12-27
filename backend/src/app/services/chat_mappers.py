"""Mappings between ORM values, framework-free values and API schemas."""

from __future__ import annotations

from collections.abc import Sequence

from app.db.enums import MessageRole, MessageStatus
from app.db.models.chat import Message
from app.schemas.chat import MessageRead, RagAnswerRead, SourceRead
from rag.domain.answer import ChatRole, ChatTurn, RagAnswer
from rag.domain.errors import ValidationError


def source_reads(sources: Sequence[object]) -> list[SourceRead]:
    """Serialize answer source snapshots to the contract shape."""
    result: list[SourceRead] = []
    for source in sources:
        if not isinstance(source, dict):
            raise ValidationError("A source snapshot is invalid.")
        result.append(
            SourceRead(
                document_name=str(source.get("document_name", "")),
                page=int(source.get("page", 0)),
                chunk_id=str(source.get("chunk_id", "")),
                score=float(source.get("score", 0.0)),
            )
        )
    return result


def answer_read(answer: RagAnswer) -> RagAnswerRead:
    """Convert a framework-free answer to its API model."""
    return RagAnswerRead(
        answer=answer.answer,
        sources=[
            SourceRead(
                document_name=source.document_name,
                page=source.page,
                chunk_id=str(source.chunk_id),
                score=source.score,
            )
            for source in answer.sources
        ],
        evidence_level=answer.evidence_level,
        confidence=answer.confidence,
        retrieval_meta=answer.retrieval_meta,
    )


def message_read(row: Message) -> MessageRead:
    """Map an ORM message to lowercase contract literals."""
    role = "user" if row.role is MessageRole.USER else "assistant"
    status = "complete" if row.status is MessageStatus.COMPLETE else "incomplete"
    return MessageRead(
        id=row.id,
        role=role,
        content=row.content,
        sources=source_reads(row.sources or []),
        status=status,
        created_at=row.created_at,
    )


def turns_from_messages(messages: Sequence[Message]) -> tuple[ChatTurn, ...]:
    """Turn persisted complete messages into trusted prompt history."""
    return tuple(
        ChatTurn(
            role=ChatRole.USER if row.role is MessageRole.USER else ChatRole.ASSISTANT,
            content=row.content,
        )
        for row in messages
        if row.status is MessageStatus.COMPLETE
    )


__all__ = ["answer_read", "message_read", "source_reads", "turns_from_messages"]
