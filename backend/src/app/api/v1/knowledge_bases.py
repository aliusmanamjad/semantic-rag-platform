from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import (
    AccessContext,
    AdminDep,
    access_context,
    knowledge_base_service,
)
from app.schemas.catalog import KnowledgeBaseRead, KnowledgeBaseWrite
from app.services.catalog import KnowledgeBaseService

router = APIRouter(prefix="/knowledge-bases", tags=["knowledge-bases"])

ContextDep = Annotated[AccessContext, Depends(access_context)]
ServiceDep = Annotated[KnowledgeBaseService, Depends(knowledge_base_service)]


@router.get("", response_model=list[KnowledgeBaseRead], summary="List knowledge bases")
def list_knowledge_bases(context: ContextDep, service: ServiceDep) -> list[KnowledgeBaseRead]:
    return service.list(context)


@router.post(
    "", response_model=KnowledgeBaseRead, status_code=status.HTTP_201_CREATED, summary="Create KB"
)
def create_knowledge_base(
    payload: KnowledgeBaseWrite, admin: AdminDep, service: ServiceDep
) -> KnowledgeBaseRead:
    return service.create(payload, admin.id)


@router.get("/{kb_id}", response_model=KnowledgeBaseRead, summary="Get knowledge base")
def get_knowledge_base(
    kb_id: uuid.UUID, context: ContextDep, service: ServiceDep
) -> KnowledgeBaseRead:
    return service.get(context, kb_id)


@router.patch("/{kb_id}", response_model=KnowledgeBaseRead, summary="Update knowledge base")
def update_knowledge_base(
    kb_id: uuid.UUID, payload: KnowledgeBaseWrite, admin: AdminDep, service: ServiceDep
) -> KnowledgeBaseRead:
    return service.update(kb_id, payload, admin.id)


@router.delete("/{kb_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete knowledge base")
def delete_knowledge_base(kb_id: uuid.UUID, admin: AdminDep, service: ServiceDep) -> None:
    service.delete(kb_id, admin.id)
