from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.logging import current_request_id
from rag.domain.errors import DomainError

logger = logging.getLogger(__name__)

_STATUS_BY_CODE = {
    "VALIDATION_ERROR": 400,
    "UNAUTHORIZED": 401,
    "FORBIDDEN": 403,
    "NOT_FOUND": 404,
    "CONFLICT": 409,
    "STATE_CONFLICT": 409,
    "RATE_LIMITED": 429,
    "SERVICE_UNAVAILABLE": 503,
    "PROCESSING_ERROR": 500,
    "INTERNAL_ERROR": 500,
}

_PUBLIC_MESSAGE_BY_CODE = {
    "VALIDATION_ERROR": "The request is invalid.",
    "UNAUTHORIZED": "Authentication is required.",
    "FORBIDDEN": "You do not have permission to perform this action.",
    "NOT_FOUND": "The requested resource was not found.",
    "CONFLICT": "The resource is in an incompatible state.",
    "STATE_CONFLICT": "The resource changed; retry the operation.",
    "RATE_LIMITED": "Too many requests. Please retry later.",
    "SERVICE_UNAVAILABLE": "A required service is unavailable.",
    "INTERNAL_ERROR": "An unexpected error occurred.",
}


def error_response(code: str, status_code: int) -> JSONResponse:
    """Build the single contract error shape without leaking internal detail."""
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": _PUBLIC_MESSAGE_BY_CODE.get(code, "The request could not be completed."),
                "request_id": current_request_id(),
            }
        },
    )


async def domain_error_handler(_request: Request, exc: DomainError) -> JSONResponse:
    """Map expected domain failures to the contract error body."""
    code = exc.code if exc.code in _STATUS_BY_CODE else "INTERNAL_ERROR"
    return error_response(code, _STATUS_BY_CODE[code])


async def validation_error_handler(_request: Request, _exc: RequestValidationError) -> JSONResponse:
    """Return a generic validation error; field details stay in structured logs."""
    return error_response("VALIDATION_ERROR", 400)


async def http_error_handler(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Map framework HTTP exceptions onto the same public error body."""
    code = {
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        405: "VALIDATION_ERROR",
        413: "VALIDATION_ERROR",
        429: "RATE_LIMITED",
    }.get(exc.status_code, "INTERNAL_ERROR")
    return error_response(code, _STATUS_BY_CODE[code])


async def unexpected_error_handler(_request: Request, exc: Exception) -> JSONResponse:
    """Log unexpected failures with context and return a safe response."""
    logger.exception("Unhandled request failure", extra={"error_type": type(exc).__name__})
    return error_response("INTERNAL_ERROR", 500)


def register_exception_handlers(app: FastAPI) -> None:
    """Attach central handlers to a FastAPI application."""
    app.add_exception_handler(DomainError, domain_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(Exception, unexpected_error_handler)
