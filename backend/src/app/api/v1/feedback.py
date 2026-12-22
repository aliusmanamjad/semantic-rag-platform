"""UAT feedback capture (signed-in and public) plus admin review."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import (
    AdminDep,
    PublicContextDep,
    UserDep,
    feedback_service_dependency,
)
from app.schemas.feedback import FeedbackPage, FeedbackRead, FeedbackWrite
from app.services.feedback import FeedbackService

router = APIRouter(tags=["feedback"])

ServiceDep = Annotated[FeedbackService, Depends(feedback_service_dependency)]


@router.post(
    "/feedback",
    response_model=FeedbackRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record feedback on an answer",
)
def record_feedback(payload: FeedbackWrite, user: UserDep, service: ServiceDep) -> FeedbackRead:
    return service.record(payload, actor_user_id=user.id)


@router.post(
    "/public/feedback",
    response_model=FeedbackRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record feedback on a public answer",
)
def record_public_feedback(
    payload: FeedbackWrite, context: PublicContextDep, service: ServiceDep
) -> FeedbackRead:
    session = context.public_session
    return service.record(payload, public_session_id=session.id if session is not None else None)


@router.get("/feedback", response_model=FeedbackPage, summary="List recorded feedback")
def list_feedback(
    admin: AdminDep,
    service: ServiceDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> FeedbackPage:
    _ = admin
    return service.listed(limit, offset)
