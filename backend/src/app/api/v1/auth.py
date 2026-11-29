from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from app.api.deps import (
    UserDep,
    auth_rate_limiter_dependency,
    auth_service_dependency,
)
from app.core.config import Settings
from app.core.rate_limit import RateLimiter, client_ip
from app.schemas.auth import LoginRequest, RegisterRequest, UserRead
from app.services.auth import AuthService, IssuedSession

router = APIRouter(prefix="/auth", tags=["auth"])

ServiceDep = Annotated[AuthService, Depends(auth_service_dependency)]
LimiterDep = Annotated[RateLimiter, Depends(auth_rate_limiter_dependency)]


@router.post(
    "/register", response_model=UserRead, status_code=status.HTTP_201_CREATED, summary="Register"
)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    service: ServiceDep,
    limiter: LimiterDep,
) -> UserRead:
    limiter.check(client_ip(dict(request.headers), request.client.host if request.client else None))
    session = service.register(payload)
    _set_cookies(response, session, request.app.state.settings)
    return session.user


@router.post("/login", response_model=UserRead, summary="Sign in")
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    service: ServiceDep,
    limiter: LimiterDep,
) -> UserRead:
    limiter.check(client_ip(dict(request.headers), request.client.host if request.client else None))
    session = service.login(payload)
    _set_cookies(response, session, request.app.state.settings)
    return session.user


@router.post("/refresh", response_model=UserRead, summary="Rotate session")
def refresh(
    request: Request,
    response: Response,
    service: ServiceDep,
    limiter: LimiterDep,
) -> UserRead:
    limiter.check(client_ip(dict(request.headers), request.client.host if request.client else None))
    session = service.refresh(request.cookies.get("refresh"))
    _set_cookies(response, session, request.app.state.settings)
    return session.user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="Sign out")
def logout(
    request: Request,
    response: Response,
    service: ServiceDep,
) -> None:
    service.logout(request.cookies.get("refresh"))
    response.delete_cookie("access", path="/")
    response.delete_cookie("refresh", path="/api/v1/auth")


@router.get("/me", response_model=UserRead, summary="Current user")
def me(user: UserDep) -> UserRead:
    return UserRead.model_validate(user)


def _set_cookies(response: Response, session: IssuedSession, settings: Settings) -> None:
    secure = settings.cookie_secure
    response.set_cookie(
        "access",
        session.access_token,
        max_age=settings.access_token_ttl_min * 60,
        httponly=True,
        samesite="lax",
        secure=secure,
        path="/",
    )
    response.set_cookie(
        "refresh",
        session.refresh_token,
        max_age=settings.refresh_token_ttl_days * 24 * 60 * 60,
        httponly=True,
        samesite="lax",
        secure=secure,
        path="/api/v1/auth",
    )
