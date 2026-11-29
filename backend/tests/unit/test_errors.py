from __future__ import annotations

from rag.domain.errors import DomainError, NotFoundError, ValidationError


def test_domain_errors_keep_stable_codes() -> None:
    assert DomainError().code == "INTERNAL_ERROR"
    assert NotFoundError().code == "NOT_FOUND"
    assert ValidationError().code == "VALIDATION_ERROR"


def test_domain_error_has_safe_default_message() -> None:
    error = DomainError()
    assert str(error) == "The operation could not be completed."
