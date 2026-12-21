"""Admin-only LLM model registry and role/KB assignment endpoints."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import AdminDep, llm_registry_service_dependency
from app.schemas.llm import (
    LlmAssignmentPatch,
    LlmAssignmentRead,
    LlmAssignmentWrite,
    LlmModelPatch,
    LlmModelRead,
    LlmModelWrite,
)
from app.services.llm_registry import LlmRegistryService

router = APIRouter(tags=["llm"])

ServiceDep = Annotated[LlmRegistryService, Depends(llm_registry_service_dependency)]


@router.get("/llm-models", response_model=list[LlmModelRead], summary="List language models")
def list_llm_models(admin: AdminDep, service: ServiceDep) -> list[LlmModelRead]:
    _ = admin
    return service.models()


@router.post(
    "/llm-models",
    response_model=LlmModelRead,
    status_code=status.HTTP_201_CREATED,
    summary="Register a language model",
)
def create_llm_model(payload: LlmModelWrite, admin: AdminDep, service: ServiceDep) -> LlmModelRead:
    return service.create_model(payload, admin.id)


@router.patch(
    "/llm-models/{model_id}", response_model=LlmModelRead, summary="Update a language model"
)
def update_llm_model(
    model_id: uuid.UUID, payload: LlmModelPatch, admin: AdminDep, service: ServiceDep
) -> LlmModelRead:
    return service.update_model(model_id, payload, admin.id)


@router.delete(
    "/llm-models/{model_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a language model",
)
def delete_llm_model(model_id: uuid.UUID, admin: AdminDep, service: ServiceDep) -> None:
    service.delete_model(model_id, admin.id)


@router.get(
    "/llm-assignments",
    response_model=list[LlmAssignmentRead],
    summary="List model assignments",
)
def list_llm_assignments(admin: AdminDep, service: ServiceDep) -> list[LlmAssignmentRead]:
    _ = admin
    return service.assignments()


@router.put(
    "/llm-assignments",
    response_model=LlmAssignmentRead,
    summary="Assign a model to a role and optional knowledge base",
)
def assign_llm(
    payload: LlmAssignmentWrite, admin: AdminDep, service: ServiceDep
) -> LlmAssignmentRead:
    return service.assign(payload, admin.id)


@router.delete(
    "/llm-assignments/{assignment_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remove a model assignment",
)
def unassign_llm(assignment_id: uuid.UUID, admin: AdminDep, service: ServiceDep) -> None:
    service.unassign(assignment_id, admin.id)


@router.patch(
    "/llm-assignments/{assignment_id}",
    response_model=LlmAssignmentRead,
    summary="Activate or shadow a model assignment",
)
def set_llm_assignment_active(
    assignment_id: uuid.UUID,
    payload: LlmAssignmentPatch,
    admin: AdminDep,
    service: ServiceDep,
) -> LlmAssignmentRead:
    return service.set_active(assignment_id, payload.is_active, admin.id)
