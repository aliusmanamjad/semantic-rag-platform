"""Authenticated and API-key grounded chat over SSE."""

from __future__ import annotations

from fastapi import APIRouter, Response
from fastapi.responses import StreamingResponse

from app.api.deps import ChatServiceDep, RagContextDep
from app.schemas.chat import RagQueryRequest

router = APIRouter(tags=["rag"])


@router.post(
    "/rag/chat",
    response_model=None,
    summary="Grounded chat stream",
    responses={200: {"content": {"text/event-stream": {}}}},
)
def rag_chat(payload: RagQueryRequest, context: RagContextDep, service: ChatServiceDep) -> Response:
    prepared = service.prepare(payload, context)
    return StreamingResponse(
        service.stream(prepared, context),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
