from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query

from app.api.deps import (
    AdminDep,
    ReviewerDep,
    admin_service_dependency,
    chat_review_service_dependency,
)
from app.schemas.admin import (
    AdminStats,
    AuditLogPage,
    ConfigPatch,
    ConfigSummary,
    UserKbAccessRead,
    UserKbAccessWrite,
    UserPage,
    UserPatch,
)
from app.schemas.auth import UserRead
from app.schemas.chat_review import ChatDetail, ChatPage
from app.services.admin import AdminService
from app.services.chat_review import ChatReviewService

router = APIRouter(tags=["admin"])

ServiceDep = Annotated[AdminService, Depends(admin_service_dependency)]
ChatReviewDep = Annotated[ChatReviewService, Depends(chat_review_service_dependency)]
LimitDep = Annotated[int, Query(ge=1, le=100)]


@router.get("/admin/stats", response_model=AdminStats, summary="Administrative statistics")
def get_admin_stats(reviewer: ReviewerDep, service: ServiceDep) -> AdminStats:
    _ = reviewer
    return service.stats()


@router.get(
    "/admin/config",
    response_model=ConfigSummary,
    summary="Active RAG pipeline configuration",
)
def get_config(reviewer: ReviewerDep, service: ServiceDep) -> ConfigSummary:
    _ = reviewer
    return service.config_summary()


@router.patch(
    "/admin/config",
    response_model=ConfigSummary,
    summary="Update RAG configuration (administrators only)",
)
def update_config(
    patch: ConfigPatch,
    admin: AdminDep,
    service: ServiceDep,
) -> ConfigSummary:
    _ = admin
    return service.update_config_overrides(patch, admin.id)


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


@router.get(
    "/users/{user_id}/kb-access",
    response_model=UserKbAccessRead,
    summary="List a user's knowledge-base access",
)
def get_user_kb_access(
    user_id: uuid.UUID, admin: AdminDep, service: ServiceDep
) -> UserKbAccessRead:
    _ = admin
    return service.kb_access(user_id)


@router.put(
    "/users/{user_id}/kb-access",
    response_model=UserKbAccessRead,
    summary="Replace a user's knowledge-base access",
)
def set_user_kb_access(
    user_id: uuid.UUID, payload: UserKbAccessWrite, admin: AdminDep, service: ServiceDep
) -> UserKbAccessRead:
    return service.set_kb_access(user_id, payload.kb_ids, admin.id)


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


@router.get("/admin/chats", response_model=ChatPage, summary="List chat conversations")
def list_chats(
    admin: AdminDep,
    service: ChatReviewDep,
    limit: LimitDep = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ChatPage:
    _ = admin
    return service.conversations(limit, offset)


@router.get(
    "/admin/chats/{conversation_id}",
    response_model=ChatDetail,
    summary="Review a chat transcript",
)
def get_chat(conversation_id: uuid.UUID, admin: AdminDep, service: ChatReviewDep) -> ChatDetail:
    return service.detail(conversation_id, admin.id)
