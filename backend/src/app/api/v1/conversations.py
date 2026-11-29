"""Conversation and message endpoints; ownership is enforced in the service."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.deps import UserDep, conversation_service_dependency
from app.schemas.chat import ConversationPage, ConversationRead, ConversationWrite, MessagePage
from app.services.conversations import ConversationService

router = APIRouter(prefix="/conversations", tags=["conversations"])

ServiceDep = Annotated[ConversationService, Depends(conversation_service_dependency)]
LimitDep = Annotated[int, Query(ge=1, le=100)]


@router.get("", response_model=ConversationPage, summary="List conversations")
def list_conversations(
    user: UserDep,
    service: ServiceDep,
    limit: LimitDep = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> ConversationPage:
    return service.list(user.id, limit, offset)


@router.post(
    "",
    response_model=ConversationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create conversation",
)
def create_conversation(
    payload: ConversationWrite, user: UserDep, service: ServiceDep
) -> ConversationRead:
    return service.create(user.id, payload.title)


@router.get("/{conversation_id}", response_model=ConversationRead, summary="Get conversation")
def get_conversation(
    conversation_id: uuid.UUID, user: UserDep, service: ServiceDep
) -> ConversationRead:
    return service.get(conversation_id, user.id)


@router.patch("/{conversation_id}", response_model=ConversationRead, summary="Rename conversation")
def rename_conversation(
    conversation_id: uuid.UUID, payload: ConversationWrite, user: UserDep, service: ServiceDep
) -> ConversationRead:
    return service.rename(conversation_id, user.id, payload.title)


@router.delete(
    "/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete conversation"
)
def delete_conversation(conversation_id: uuid.UUID, user: UserDep, service: ServiceDep) -> None:
    service.delete(conversation_id, user.id)


@router.get("/{conversation_id}/messages", response_model=MessagePage, summary="List messages")
def list_messages(
    conversation_id: uuid.UUID,
    user: UserDep,
    service: ServiceDep,
    limit: LimitDep = 20,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> MessagePage:
    return service.messages(conversation_id, user.id, limit, offset)
