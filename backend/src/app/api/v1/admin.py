from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import AdminDep, ReviewerDep, admin_service_dependency
from app.schemas.admin import AdminStats, AuditLogPage, UserPage, UserPatch
from app.schemas.auth import UserRead
from app.services.admin import AdminService

router = APIRouter(tags=["admin"])

ServiceDep = Annotated[AdminService, Depends(admin_service_dependency)]
LimitDep = Annotated[int, Query(ge=1, le=100)]


@router.get("/admin/stats", response_model=AdminStats, summary="Administrative statistics")
def get_admin_stats(reviewer: ReviewerDep, service: ServiceDep) -> AdminStats:
    _ = reviewer
    return service.stats()


@router.get("/users", response_model=UserPage, summary="List users")
def list_users(
    admin: AdminDep,
    service: ServiceDep,
    limit: LimitDep = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> UserPage:
    _ = admin
    return service.users(limit, offset)


@router.patch("/users/{user_id}", response_model=UserRead, summary="Update user access")
def update_user(
    user_id: uuid.UUID, payload: UserPatch, admin: AdminDep, service: ServiceDep
) -> UserRead:
    return service.update_user(user_id, payload, admin.id)


@router.get("/audit-logs", response_model=AuditLogPage, summary="List audit events")
def list_audit_logs(
    reviewer: ReviewerDep,
    service: ServiceDep,
    limit: LimitDep = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
    action: Annotated[str | None, Query(max_length=64)] = None,
    target: Annotated[str | None, Query(max_length=64)] = None,
) -> AuditLogPage:
    _ = reviewer
    return service.audit_logs(limit, offset, action=action, target=target)
