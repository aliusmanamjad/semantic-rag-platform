"""Persist UAT verdicts on assistant answers for later quality review."""

from __future__ import annotations

import uuid

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.chat import UatFeedback
from app.schemas.feedback import FeedbackPage, FeedbackRead, FeedbackWrite


class FeedbackService:
    """Record approve/disapprove verdicts and list them for administrators."""

    def __init__(self, session: Session) -> None:
        self._session = session

    def record(
        self,
        payload: FeedbackWrite,
        *,
        actor_user_id: uuid.UUID | None = None,
        public_session_id: uuid.UUID | None = None,
    ) -> FeedbackRead:
        row = UatFeedback(
            message_ref=payload.message_ref,
            question=payload.question,
            answer=payload.answer,
            verdict=payload.verdict,
            comment=payload.comment,
            actor_user_id=actor_user_id,
            public_session_id=public_session_id,
        )
        self._session.add(row)
        self._session.commit()
        self._session.refresh(row)
        return _read(row)

    def listed(self, limit: int, offset: int) -> FeedbackPage:
        total = self._session.scalar(select(func.count()).select_from(UatFeedback)) or 0
        rows = self._session.scalars(
            select(UatFeedback).order_by(UatFeedback.created_at.desc()).limit(limit).offset(offset)
        ).all()
        return FeedbackPage(
            items=[_read(row) for row in rows], total=total, limit=limit, offset=offset
        )


def _read(row: UatFeedback) -> FeedbackRead:
    return FeedbackRead(
        id=row.id,
        message_ref=row.message_ref,
        question=row.question,
        answer=row.answer,
        verdict=row.verdict,
        comment=row.comment,
        actor_user_id=row.actor_user_id,
        public_session_id=row.public_session_id,
        created_at=row.created_at,
    )


__all__ = ["FeedbackService"]
