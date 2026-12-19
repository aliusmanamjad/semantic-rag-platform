"""Owner-scoped conversation and message persistence."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.db.enums import MessageRole, MessageStatus
from app.db.models.chat import Conversation, Message
from app.schemas.chat import (
    ConversationPage,
    ConversationRead,
    MessagePage,
    SourceRead,
)
from app.services.audit import AuditService
from app.services.chat_mappers import message_read, turns_from_messages
from rag.domain.answer import ChatTurn
from rag.domain.errors import NotFoundError

_TITLE_CHARS = 160


class ConversationService:
    """All conversation queries include the owner filter in SQL."""

    def __init__(self, settings: Settings, session: Session) -> None:
        self._settings = settings
        self._session = session
        self._audit = AuditService(session)

    def create(self, user_id: uuid.UUID, title: str | None = None) -> ConversationRead:
        conversation = Conversation(
            owner_user_id=user_id,
            title=self._clean_title(title),
        )
        self._session.add(conversation)
        self._audit.record(
            "CONVERSATION_CREATED",
            target_type="conversation",
            target_id=conversation.id,
            actor_user_id=user_id,
        )
        self._session.commit()
        self._session.refresh(conversation)
        return self._read(conversation, 0)

    def list(self, user_id: uuid.UUID, limit: int, offset: int) -> ConversationPage:
        count = (
            select(func.count())
            .select_from(Message)
            .where(Message.conversation_id == Conversation.id)
            .scalar_subquery()
        )
        condition = Conversation.owner_user_id == user_id
        total = int(self._session.scalar(select(func.count()).where(condition)) or 0)
        rows = self._session.execute(
            select(Conversation, count)
            .where(condition)
            .order_by(Conversation.updated_at.desc())
            .limit(limit)
            .offset(offset)
        ).all()
        return ConversationPage(
            items=[self._read(row, int(message_count)) for row, message_count in rows],
            total=total,
            limit=limit,
            offset=offset,
        )

    def get(self, conversation_id: uuid.UUID, user_id: uuid.UUID) -> ConversationRead:
        conversation = self._owned(conversation_id, user_id)
        return self._read(conversation, self._count_messages(conversation_id))

    def rename(
        self, conversation_id: uuid.UUID, user_id: uuid.UUID, title: str | None
    ) -> ConversationRead:
        conversation = self._owned(conversation_id, user_id)
        if title is not None:
            conversation.title = self._clean_title(title)
        self._audit.record(
            "CONVERSATION_RENAMED",
            target_type="conversation",
            target_id=conversation_id,
            actor_user_id=user_id,
        )
        self._session.commit()
        self._session.refresh(conversation)
        return self._read(conversation, self._count_messages(conversation_id))

    def delete(self, conversation_id: uuid.UUID, user_id: uuid.UUID) -> None:
        conversation = self._owned(conversation_id, user_id)
        self._session.delete(conversation)
        self._audit.record(
            "CONVERSATION_DELETED",
            target_type="conversation",
            target_id=conversation_id,
            actor_user_id=user_id,
        )
        self._session.commit()

    def messages(
        self, conversation_id: uuid.UUID, user_id: uuid.UUID, limit: int, offset: int
    ) -> MessagePage:
        self._owned(conversation_id, user_id)
        total = self._count_messages(conversation_id)
        rows = self._session.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.asc(), Message.id.asc())
            .limit(limit)
            .offset(offset)
        ).all()
        return MessagePage(
            items=[message_read(row) for row in rows],
            total=total,
            limit=limit,
            offset=offset,
        )

    def history(self, conversation_id: uuid.UUID, user_id: uuid.UUID) -> tuple[ChatTurn, ...]:
        self._owned(conversation_id, user_id)
        limit = self._settings.chat_history_turns * 2
        rows = self._session.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(limit)
        ).all()
        return turns_from_messages(tuple(reversed(rows)))

    def persist_user(self, conversation_id: uuid.UUID, content: str) -> None:
        self._session.add(
            Message(
                conversation_id=conversation_id,
                role=MessageRole.USER,
                content=content,
                created_at=self._next_created_at(conversation_id),
            )
        )
        self._session.commit()
        self._session.expire_all()

    def persist_assistant(
        self,
        conversation_id: uuid.UUID,
        content: str,
        sources: list[SourceRead],
        complete: bool,
        *,
        latency_ms: int | None = None,
        first_token_ms: int | None = None,
    ) -> None:
        self._session.add(
            Message(
                conversation_id=conversation_id,
                role=MessageRole.ASSISTANT,
                content=content,
                sources=[item.model_dump(mode="json") for item in sources],
                status=MessageStatus.COMPLETE if complete else MessageStatus.INCOMPLETE,
                created_at=self._next_created_at(conversation_id),
                latency_ms=latency_ms,
                first_token_ms=first_token_ms,
            )
        )
        self._session.commit()

    def title_for(self, question: str) -> str:
        cleaned = " ".join(question.split())
        return cleaned[: self._settings.chat_title_max_chars] or self._settings.chat_default_title

    def _owned(self, conversation_id: uuid.UUID, user_id: uuid.UUID) -> Conversation:
        conversation = self._session.scalar(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.owner_user_id == user_id,
            )
        )
        if conversation is None:
            raise NotFoundError("Conversation not found.")
        return conversation

    def _count_messages(self, conversation_id: uuid.UUID) -> int:
        return int(
            self._session.scalar(
                select(func.count())
                .select_from(Message)
                .where(Message.conversation_id == conversation_id)
            )
            or 0
        )

    def _next_created_at(self, conversation_id: uuid.UUID) -> datetime:
        newest = self._session.scalar(
            select(func.max(Message.created_at)).where(Message.conversation_id == conversation_id)
        )
        now = datetime.now(UTC)
        return now if newest is None else max(now, newest + timedelta(microseconds=1))

    def _read(self, conversation: Conversation, message_count: int) -> ConversationRead:
        return ConversationRead(
            id=conversation.id,
            title=conversation.title,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
            message_count=message_count,
        )

    def _clean_title(self, title: str | None) -> str:
        cleaned = " ".join((title or self._settings.chat_default_title).split())
        return cleaned[:_TITLE_CHARS] or self._settings.chat_default_title


__all__ = ["ConversationService"]
