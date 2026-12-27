"""Temporary UAT participant identity, feedback and grouped transcript review."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import AdminDep, PublicContextDep, uat_service_dependency
from app.schemas.uat import (
    UatFeedbackWrite,
    UatIdentityRead,
    UatIdentityWrite,
    UatParticipantsPage,
    UatTurnRead,
)
from app.services.uat import UatService

router = APIRouter(tags=["uat"])

ServiceDep = Annotated[UatService, Depends(uat_service_dependency)]


@router.get(
    "/public/uat/identity",
    response_model=UatIdentityRead | None,
    summary="Get current UAT participant identity",
)
def get_uat_identity(context: PublicContextDep, service: ServiceDep) -> UatIdentityRead | None:
    return service.identity(context)


@router.post(
    "/public/uat/identity",
    response_model=UatIdentityRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register UAT participant identity",
)
def register_uat_identity(
    payload: UatIdentityWrite, context: PublicContextDep, service: ServiceDep
) -> UatIdentityRead:
    return service.register(context, payload)


@router.post(
    "/public/uat/feedback",
    response_model=UatTurnRead,
    status_code=status.HTTP_201_CREATED,
    summary="Record UAT verdict on a public answer",
)
def record_uat_feedback(
    payload: UatFeedbackWrite, context: PublicContextDep, service: ServiceDep
) -> UatTurnRead:
    return service.record_verdict(context, payload)


@router.get(
    "/admin/uat/participants",
    response_model=UatParticipantsPage,
    summary="List UAT participants with their transcripts and feedback",
)
def list_uat_participants(
    admin: AdminDep,
    service: ServiceDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> UatParticipantsPage:
    _ = admin
    return service.participants(limit, offset)
