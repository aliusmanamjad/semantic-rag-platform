"""Admin-only API client management."""

from __future__ import annotations

import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.deps import AdminDep, api_client_service_dependency
from app.schemas.chat import ApiClientRead, ApiClientWithKey, ApiClientWrite
from app.services.api_clients import ApiClientService

router = APIRouter(prefix="/api-clients", tags=["api-clients"])

ServiceDep = Annotated[ApiClientService, Depends(api_client_service_dependency)]


@router.get("", response_model=list[ApiClientRead], summary="List API clients")
def list_api_clients(admin: AdminDep, service: ServiceDep) -> list[ApiClientRead]:
    _ = admin
    return service.list()


@router.post(
    "",
    response_model=ApiClientWithKey,
    status_code=status.HTTP_201_CREATED,
    summary="Create API client",
)
def create_api_client(
    payload: ApiClientWrite, admin: AdminDep, service: ServiceDep
) -> ApiClientWithKey:
    return service.create(payload, admin.id)


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Revoke API client")
def revoke_api_client(client_id: uuid.UUID, admin: AdminDep, service: ServiceDep) -> None:
    service.revoke(client_id, admin.id)
