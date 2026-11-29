from __future__ import annotations


class DomainError(Exception):
    """Framework-free base for expected application failures."""

    code = "INTERNAL_ERROR"

    def __init__(self, message: str | None = None) -> None:
        self.message = message or "The operation could not be completed."
        super().__init__(self.message)


class ValidationError(DomainError):
    code = "VALIDATION_ERROR"


class NotFoundError(DomainError):
    code = "NOT_FOUND"


class ForbiddenError(DomainError):
    code = "FORBIDDEN"


class UnauthorizedError(DomainError):
    code = "UNAUTHORIZED"


class ConflictError(DomainError):
    code = "CONFLICT"


class RateLimitError(DomainError):
    code = "RATE_LIMITED"


class ServiceUnavailableError(DomainError):
    code = "SERVICE_UNAVAILABLE"


class StateTransitionError(DomainError):
    code = "STATE_CONFLICT"


class ProcessingError(DomainError):
    """A document could not be extracted, OCR'd or normalized."""

    code = "PROCESSING_ERROR"
