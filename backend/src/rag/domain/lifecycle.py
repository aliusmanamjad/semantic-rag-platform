"""Document lifecycle state machine. Pure, framework-free logic."""

from __future__ import annotations

from rag.domain.enums import DocumentStatus, JobStep
from rag.domain.errors import StateTransitionError

_TRANSIENT: frozenset[DocumentStatus] = frozenset(
    {
        DocumentStatus.VALIDATING,
        DocumentStatus.EXTRACTING,
        DocumentStatus.OCR_PENDING,
        DocumentStatus.OCR_PROCESSING,
        DocumentStatus.NORMALIZING,
        DocumentStatus.DUPLICATE_CHECK,
        DocumentStatus.REVIEW_REQUIRED,
        DocumentStatus.APPROVED,
        DocumentStatus.CHUNKING,
        DocumentStatus.EMBEDDING,
        DocumentStatus.INDEXING,
    }
)

ALLOWED_TRANSITIONS: dict[DocumentStatus, frozenset[DocumentStatus]] = {
    DocumentStatus.DISCOVERED: frozenset({DocumentStatus.VALIDATING, DocumentStatus.FAILED}),
    DocumentStatus.VALIDATING: frozenset(
        {DocumentStatus.EXTRACTING, DocumentStatus.REJECTED, DocumentStatus.FAILED}
    ),
    DocumentStatus.EXTRACTING: frozenset(
        {
            DocumentStatus.OCR_PENDING,
            DocumentStatus.NORMALIZING,
            DocumentStatus.REJECTED,
            DocumentStatus.FAILED,
        }
    ),
    DocumentStatus.OCR_PENDING: frozenset(
        {DocumentStatus.OCR_PROCESSING, DocumentStatus.NORMALIZING, DocumentStatus.FAILED}
    ),
    DocumentStatus.OCR_PROCESSING: frozenset({DocumentStatus.NORMALIZING, DocumentStatus.FAILED}),
    DocumentStatus.NORMALIZING: frozenset({DocumentStatus.DUPLICATE_CHECK, DocumentStatus.FAILED}),
    DocumentStatus.DUPLICATE_CHECK: frozenset(
        {DocumentStatus.REVIEW_REQUIRED, DocumentStatus.APPROVED, DocumentStatus.FAILED}
    ),
    DocumentStatus.REVIEW_REQUIRED: frozenset(
        {DocumentStatus.APPROVED, DocumentStatus.REJECTED, DocumentStatus.FAILED}
    ),
    DocumentStatus.APPROVED: frozenset({DocumentStatus.CHUNKING, DocumentStatus.FAILED}),
    DocumentStatus.CHUNKING: frozenset({DocumentStatus.EMBEDDING, DocumentStatus.FAILED}),
    DocumentStatus.EMBEDDING: frozenset({DocumentStatus.INDEXING, DocumentStatus.FAILED}),
    DocumentStatus.INDEXING: frozenset({DocumentStatus.INDEXED, DocumentStatus.FAILED}),
    DocumentStatus.FAILED: _TRANSIENT,
    DocumentStatus.INDEXED: frozenset(),
    DocumentStatus.REJECTED: frozenset(),
}

_STEP_STATE: dict[JobStep, DocumentStatus] = {
    JobStep.VALIDATE: DocumentStatus.VALIDATING,
    JobStep.EXTRACT: DocumentStatus.EXTRACTING,
    JobStep.OCR: DocumentStatus.OCR_PENDING,
    JobStep.NORMALIZE: DocumentStatus.NORMALIZING,
    JobStep.DEDUPE: DocumentStatus.DUPLICATE_CHECK,
    JobStep.CHUNK: DocumentStatus.CHUNKING,
    JobStep.EMBED: DocumentStatus.EMBEDDING,
    JobStep.INDEX: DocumentStatus.INDEXING,
}


def initial_state() -> DocumentStatus:
    """State assigned when a document version is first discovered."""
    return DocumentStatus.DISCOVERED


def can_transition(current: DocumentStatus, target: DocumentStatus) -> bool:
    """Return whether the state change is permitted."""
    return target in ALLOWED_TRANSITIONS[current]


def assert_transition(current: DocumentStatus, target: DocumentStatus) -> None:
    """Raise a domain error when the state change is not permitted."""
    if not can_transition(current, target):
        raise StateTransitionError(f"{current.value} -> {target.value}")


def retry_state(step: JobStep) -> DocumentStatus:
    """Map a failed job step to the status it must re-enter."""
    return _STEP_STATE[step]


def is_pending(state: DocumentStatus) -> bool:
    """Return whether the document is still moving through the pipeline."""
    return state in _TRANSIENT


def is_terminal(state: DocumentStatus) -> bool:
    """Return whether no further transition is allowed."""
    return not ALLOWED_TRANSITIONS[state]
