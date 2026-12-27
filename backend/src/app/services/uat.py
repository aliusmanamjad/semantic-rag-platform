"""Temporary UAT participant identity and per-question transcript storage."""

from __future__ import annotations

import uuid
from collections import defaultdict
from datetime import UTC, datetime
from typing import cast

from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session, sessionmaker

from app.db.models.auth import PublicSession
from app.db.models.chat import UatTranscript
from app.schemas.uat import (
    UatFeedbackWrite,
    UatIdentityRead,
    UatIdentityWrite,
    UatParticipantRead,
    UatParticipantsPage,
    UatTurnRead,
    Verdict,
)
from app.services.access import AccessContext
from rag.domain.errors import NotFoundError, UnauthorizedError

CLEAN_NAME_MAX = 120


def clean_name(value: str) -> str:
    """Sanitize a participant name before using it in an answer greeting."""
    kept = "".join(char for char in value.strip() if char.isalnum() or char in " '-._")
    return " ".join(kept.split())[:CLEAN_NAME_MAX]


def greeting_for(context: AccessContext) -> str | None:
    """Return the temporary UAT greeting for an identified public participant."""
    session = context.public_session
    if session is None or not session.uat_name:
        return None
    name = clean_name(session.uat_name)
    return f"Hi {name}," if name else None


class UatService:
    """Register UAT participants, store their Q&A turns and verdicts, group for review."""

    def __init__(self, factory: sessionmaker[Session]) -> None:
        self._factory = factory

    def identity(self, context: AccessContext) -> UatIdentityRead | None:
        session = context.public_session
        if session is None or session.uat_name is None or session.uat_contact is None:
            return None
        registered_at = session.uat_registered_at or session.created_at
        return UatIdentityRead(
            name=session.uat_name, contact=session.uat_contact, registered_at=registered_at
        )

    def register(self, context: AccessContext, payload: UatIdentityWrite) -> UatIdentityRead:
        if context.public_session is None:
            raise UnauthorizedError("A public session is required.")
        session_id = context.public_session.id
        with self._factory() as session, session.begin():
            record = session.get(PublicSession, session_id)
            if record is None:
                raise NotFoundError("The public session is invalid.")
            record.uat_name = payload.name
            record.uat_contact = payload.contact
            record.uat_registered_at = datetime.now(UTC)
            return UatIdentityRead(
                name=record.uat_name,
                contact=record.uat_contact,
                registered_at=record.uat_registered_at,
            )

    def record_turn(
        self,
        context: AccessContext,
        *,
        message_ref: str | None,
        question: str,
        answer: str,
        confidence: str | None = None,
        evidence_level: str | None = None,
        sources: list[dict[str, object]] | None = None,
        execution_trace: dict[str, object] | None = None,
    ) -> None:
        """Persist one public Q&A pair against the UAT participant's identity."""
        session_record = context.public_session
        if session_record is None or not session_record.uat_name or not session_record.uat_contact:
            return
        ref = message_ref or uuid.uuid4().hex
        with self._factory() as session, session.begin():
            existing = session.scalar(
                select(UatTranscript).where(
                    UatTranscript.public_session_id == session_record.id,
                    UatTranscript.message_ref == ref,
                )
            )
            if existing is None:
                existing = UatTranscript(
                    message_ref=ref,
                    public_session_id=session_record.id,
                    participant_name=session_record.uat_name,
                    participant_contact=session_record.uat_contact,
                )
                session.add(existing)
            existing.question = question
            existing.answer = answer
            existing.confidence = confidence
            existing.evidence_level = evidence_level
            existing.sources = sources
            existing.execution_trace = execution_trace

    def record_verdict(self, context: AccessContext, payload: UatFeedbackWrite) -> UatTurnRead:
        session_record = context.public_session
        if session_record is None:
            raise NotFoundError("The transcript was not found.")
        with self._factory() as session, session.begin():
            row = session.scalar(
                select(UatTranscript).where(
                    UatTranscript.public_session_id == session_record.id,
                    UatTranscript.message_ref == payload.message_ref,
                )
            )
            if row is None:
                raise NotFoundError("The transcript was not found.")
            row.verdict = payload.verdict
            row.comment = payload.comment
            row.feedback_at = datetime.now(UTC)
            session.flush()
            return _read(row)

    def participants(self, limit: int, offset: int) -> UatParticipantsPage:
        with self._factory() as session:
            grouped = select(
                UatTranscript.participant_name, UatTranscript.participant_contact
            ).group_by(UatTranscript.participant_name, UatTranscript.participant_contact)
            total = int(session.scalar(select(func.count()).select_from(grouped.subquery())) or 0)
            keys = session.execute(
                select(UatTranscript.participant_name, UatTranscript.participant_contact)
                .group_by(UatTranscript.participant_name, UatTranscript.participant_contact)
                .order_by(desc(func.max(UatTranscript.created_at)))
                .limit(limit)
                .offset(offset)
            ).all()
            if not keys:
                return UatParticipantsPage(items=[], total=total, limit=limit, offset=offset)
            pairs = list(keys)
            rows = session.scalars(
                select(UatTranscript)
                .where(
                    or_(
                        *(
                            (UatTranscript.participant_name == name)
                            & (UatTranscript.participant_contact == contact)
                            for name, contact in pairs
                        )
                    )
                )
                .order_by(UatTranscript.created_at.asc(), UatTranscript.id.asc())
            ).all()
            by_key: dict[tuple[str, str], list[UatTranscript]] = defaultdict(list)
            for row in rows:
                by_key[(row.participant_name, row.participant_contact)].append(row)
            items = [
                _participant(name, contact, by_key[(name, contact)]) for name, contact in pairs
            ]
            return UatParticipantsPage(items=items, total=total, limit=limit, offset=offset)


def _participant(name: str, contact: str, rows: list[UatTranscript]) -> UatParticipantRead:
    verdicts = [row.verdict for row in rows]
    return UatParticipantRead(
        name=name,
        contact=contact,
        question_count=len(rows),
        feedback_count=sum(verdict in ("approved", "disapproved") for verdict in verdicts),
        approved_count=sum(verdict == "approved" for verdict in verdicts),
        disapproved_count=sum(verdict == "disapproved" for verdict in verdicts),
        turns=[_read(row) for row in rows],
    )


def _read(row: UatTranscript) -> UatTurnRead:
    return UatTurnRead(
        id=row.id,
        message_ref=row.message_ref,
        question=row.question,
        answer=row.answer,
        verdict=cast_verdict(row.verdict),
        comment=row.comment,
        confidence=row.confidence,
        evidence_level=row.evidence_level,
        sources=row.sources,
        execution_trace=row.execution_trace,
        created_at=row.created_at,
        feedback_at=row.feedback_at,
    )


def cast_verdict(value: str | None) -> Verdict | None:
    if value in ("approved", "disapproved"):
        return cast(Verdict, value)
    return None


__all__ = ["UatService", "clean_name", "greeting_for"]
