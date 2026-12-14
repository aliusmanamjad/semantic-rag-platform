from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import ReviewerDep, duplicate_service_dependency
from app.schemas.duplicates import (
    DuplicateCandidateRead,
    DuplicateDecisionRequest,
    DuplicatePage,
)
from app.services.duplicates import DuplicateService

router = APIRouter(prefix="/duplicates", tags=["duplicates"])

ServiceDep = Annotated[DuplicateService, Depends(duplicate_service_dependency)]
LimitDep = Annotated[int, Query(ge=1, le=100)]


@router.get("", response_model=DuplicatePage, summary="List duplicate candidates")
def list_duplicates(
    reviewer: ReviewerDep,
    service: ServiceDep,
    status: str | None = None,
    limit: LimitDep = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> DuplicatePage:
    _ = reviewer
    return service.list(status, limit, offset)


@router.post(
    "/{candidate_id}/decision",
    response_model=DuplicateCandidateRead,
    summary="Record a duplicate decision",
)
def decide_duplicate(
    candidate_id: uuid.UUID,
    payload: DuplicateDecisionRequest,
    reviewer: ReviewerDep,
    service: ServiceDep,
) -> DuplicateCandidateRead:
    return service.decide(candidate_id, payload, reviewer.id)
