"""Config-gated anonymous sessions and session-scoped public chat."""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.responses import StreamingResponse

from app.api.deps import (
    ChatServiceDep,
    PublicContextDep,
    faq_service_dependency,
    public_rate_limiter_dependency,
    public_session_service_dependency,
)
from app.core.rate_limit import RateLimiter, client_ip
from app.core.security import hash_token
from app.schemas.chat import PublicSessionRead, RagQueryRequest
from app.schemas.faq import FaqRead
from app.services.faq_cache import FaqService
from app.services.public_sessions import PublicSessionService

router = APIRouter(prefix="/public", tags=["public"])

ServiceDep = Annotated[PublicSessionService, Depends(public_session_service_dependency)]
FaqDep = Annotated[FaqService, Depends(faq_service_dependency)]


@router.get("/faqs", response_model=list[FaqRead], summary="Frequently asked questions")
def list_faqs(service: FaqDep) -> list[FaqRead]:
    """Repeated questions with their latest answer, for the public FAQ page."""
    return service.listed()


@router.post(
    "/sessions",
    response_model=PublicSessionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create public session",
)
def create_public_session(
    request: Request,
    response: Response,
    service: ServiceDep,
    limiter: Annotated[RateLimiter, Depends(public_rate_limiter_dependency)],
) -> PublicSessionRead:
    # Reuse the browser's live session instead of minting a new one on every
    # page load: that would burn the rate limit and drop in-memory history.
    resumed = service.resume(request.cookies.get("pubsid"))
    if resumed is not None:
        return resumed
    ip = client_ip(dict(request.headers), request.client.host if request.client else None)
    limiter.check(ip)
    token, session = service.create(hash_token(ip))
    settings = request.app.state.settings
    response.set_cookie(
        "pubsid",
        token,
        max_age=settings.public_session_ttl_hours * 60 * 60,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
        path="/",
    )
    return session


@router.post(
    "/chat",
    response_model=None,
    summary="Public grounded chat stream",
    responses={200: {"content": {"text/event-stream": {}}}},
)
def public_chat(
    payload: RagQueryRequest, context: PublicContextDep, service: ChatServiceDep
) -> Response:
    prepared = service.prepare(payload, context)
    return StreamingResponse(
        service.stream(prepared, context),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
