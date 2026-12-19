from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.auth import User
from app.db.models.chat import Conversation, Message
from app.schemas.chat_review import ChatDetail, ChatMessageRead, ChatPage, ChatSummary
from app.services.audit import AuditService
from rag.domain.errors import NotFoundError


class ChatReviewService:
    """Admin-only review of chat conversations; every transcript read is audited."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._audit = AuditService(session)

    def conversations(self, limit: int, offset: int) -> ChatPage:
        counts = (
            select(
                Message.conversation_id.label("conversation_id"),
                func.count(Message.id).label("message_count"),
                func.max(Message.created_at).label("last_message_at"),
            )
            .group_by(Message.conversation_id)
            .subquery()
        )
        total = self._session.scalar(select(func.count()).select_from(Conversation)) or 0
        rows = self._session.execute(
            select(
                Conversation,
                User.email,
                func.coalesce(counts.c.message_count, 0),
                counts.c.last_message_at,
            )
            .outerjoin(User, User.id == Conversation.owner_user_id)
            .outerjoin(counts, counts.c.conversation_id == Conversation.id)
            .order_by(func.coalesce(counts.c.last_message_at, Conversation.created_at).desc())
            .limit(limit)
            .offset(offset)
        ).all()
        return ChatPage(
            items=[
                self._summary(conversation, email, message_count, last_message_at)
                for conversation, email, message_count, last_message_at in rows
            ],
            total=total,
            limit=limit,
            offset=offset,
        )

    def detail(self, conversation_id: uuid.UUID, actor_id: uuid.UUID) -> ChatDetail:
        row = self._session.execute(
            select(Conversation, User.email)
            .outerjoin(User, User.id == Conversation.owner_user_id)
            .where(Conversation.id == conversation_id)
        ).one_or_none()
        if row is None:
            raise NotFoundError("Conversation not found.")
        conversation, owner_email = row
        messages = self._session.scalars(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_at, Message.id)
        ).all()
        self._audit.record(
            "CHAT_TRANSCRIPT_VIEWED",
            target_type="conversation",
            target_id=conversation.id,
            actor_user_id=actor_id,
        )
        self._session.commit()
        last_message_at = messages[-1].created_at if messages else None
        return ChatDetail(
            conversation=self._summary(conversation, owner_email, len(messages), last_message_at),
            messages=[
                ChatMessageRead(
                    id=message.id,
                    role=message.role,
                    content=message.content,
                    source_count=len(message.sources or []),
                    status=message.status,
                    latency_ms=message.latency_ms,
                    first_token_ms=message.first_token_ms,
                    created_at=message.created_at,
                )
                for message in messages
            ],
        )

    @staticmethod
    def _summary(
        conversation: Conversation,
        owner_email: str | None,
        message_count: int,
        last_message_at: datetime | None,
    ) -> ChatSummary:
        return ChatSummary(
            id=conversation.id,
            title=conversation.title,
            owner_email=owner_email,
            public_session_id=conversation.public_session_id,
            message_count=int(message_count or 0),
            last_message_at=last_message_at,
            created_at=conversation.created_at,
        )
