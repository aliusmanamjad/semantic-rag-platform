"""Framework-free domain primitives shared by the engine and adapters."""

from rag.domain.enums import (
    DecisionOutcome,
    DocumentStatus,
    DuplicateLevel,
    DuplicateStatus,
    JobStatus,
    JobStep,
    PageClass,
)
from rag.domain.errors import DomainError, StateTransitionError, ValidationError
from rag.domain.files import content_path, has_pdf_signature, sanitize_filename, sha256_bytes
from rag.domain.lifecycle import (
    ALLOWED_TRANSITIONS,
    assert_transition,
    can_transition,
    initial_state,
    is_pending,
    is_terminal,
    retry_state,
)

__all__ = [
    "ALLOWED_TRANSITIONS",
    "DecisionOutcome",
    "DomainError",
    "DocumentStatus",
    "DuplicateLevel",
    "DuplicateStatus",
    "JobStatus",
    "JobStep",
    "PageClass",
    "StateTransitionError",
    "ValidationError",
    "assert_transition",
    "can_transition",
    "content_path",
    "has_pdf_signature",
    "initial_state",
    "is_pending",
    "is_terminal",
    "retry_state",
    "sanitize_filename",
    "sha256_bytes",
]
