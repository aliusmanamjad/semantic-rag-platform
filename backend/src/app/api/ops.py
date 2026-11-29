from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends

from app.api.deps import readiness_service_dependency
from app.schemas.ops import HealthResponse, ReadinessResponse
from app.services.ops import ReadinessService

router = APIRouter(tags=["ops"])


@router.get("/health", response_model=HealthResponse, summary="Liveness probe")
def health() -> HealthResponse:
    return HealthResponse()


@router.get("/ready", response_model=ReadinessResponse, summary="Dependency readiness probe")
def ready(
    service: Annotated[ReadinessService, Depends(readiness_service_dependency)],
) -> ReadinessResponse:
    return service.check()
