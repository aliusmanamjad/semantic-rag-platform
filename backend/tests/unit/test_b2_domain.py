from __future__ import annotations

import io
import uuid

import pytest

from app.core.config import Settings
from app.core.rate_limit import RateLimiter, parse_rate_limit
from app.core.security import PasswordManager, TokenManager, hash_token, new_opaque_token
from rag.domain.enums import DocumentStatus, JobStep
from rag.domain.errors import RateLimitError, StateTransitionError, ValidationError
from rag.domain.files import content_path, has_pdf_signature, sanitize_filename
from rag.domain.lifecycle import (
    assert_transition,
    can_transition,
    is_pending,
    is_terminal,
    retry_state,
)
from rag.ports import LocalFileStore
from rag.services import validate_upload


def test_filename_and_pdf_signature() -> None:
    assert sanitize_filename("../../C:\\tmp\\My Report!.pdf") == "My_Report.pdf"
    assert has_pdf_signature(b"%PDF-1.7 rest")
    assert not has_pdf_signature(b"%PNG-")
    assert content_path("abcdef" * 10).as_posix().startswith("ab/")


def test_lifecycle_transitions_and_retry() -> None:
    assert can_transition(DocumentStatus.DISCOVERED, DocumentStatus.VALIDATING)
    assert not can_transition(DocumentStatus.INDEXED, DocumentStatus.VALIDATING)
    assert is_pending(DocumentStatus.CHUNKING)
    assert is_terminal(DocumentStatus.REJECTED)
    assert retry_state(JobStep.OCR) == DocumentStatus.OCR_PENDING
    with pytest.raises(StateTransitionError):
        assert_transition(DocumentStatus.FAILED, DocumentStatus.INDEXED)


def test_upload_validation_uses_full_digest(test_settings: Settings) -> None:
    payload = b"%PDF-1.4\nbody\n"
    with pytest.raises(ValidationError):
        validate_upload(
            filename="x.txt",
            head=b"%PDF-",
            size=len(payload),
            max_bytes=test_settings.max_upload_bytes,
            sha256="a" * 64,
        )
    result = validate_upload(
        filename="x.pdf",
        head=payload[:5],
        size=len(payload),
        max_bytes=test_settings.max_upload_bytes,
        sha256="B" * 64,
    )
    assert result.status == DocumentStatus.DISCOVERED
    assert result.sha256 == "b" * 64


def test_password_and_token_managers(test_settings: Settings) -> None:
    passwords = PasswordManager(test_settings)
    digest = passwords.hash("CorrectHorseBatteryStaple")
    assert passwords.verify(digest, "CorrectHorseBatteryStaple")
    assert not passwords.verify(digest, "wrong")
    tokens = TokenManager(test_settings)
    token, _ = tokens.issue_access(uuid.uuid4())
    assert tokens.decode_access(token) is not None
    assert tokens.decode_access(token + "tampered") is None
    assert hash_token(new_opaque_token()) != new_opaque_token()


def test_rate_limit_rule_parsing() -> None:
    assert parse_rate_limit("5/minute").window_sec == 60
    with pytest.raises(ValueError):
        parse_rate_limit("unlimited")


class _Redis:
    def __init__(self, value: int = 1) -> None:
        self.value = value

    def eval(self, *_args: object) -> int:
        return self.value


def test_rate_limiter_enforces_limit() -> None:
    limiter = RateLimiter(
        _Redis(),  # type: ignore[arg-type] - test double implements only eval
        parse_rate_limit("2/minute"),
        "test",
    )
    limiter.check("127.0.0.1")
    exceeded = RateLimiter(
        _Redis(3),  # type: ignore[arg-type] - test double implements only eval
        parse_rate_limit("2/minute"),
        "test",
    )
    with pytest.raises(RateLimitError):
        exceeded.check("127.0.0.1")


def test_local_file_store_is_atomic_and_hash_addressed(test_settings: Settings) -> None:
    store = LocalFileStore(test_settings.documents_dir, test_settings.processing_dir)
    payload = b"%PDF-1.4\natomic\n"
    first = store.save_stream(
        io.BytesIO(payload),
        max_bytes=test_settings.max_upload_bytes,
        chunk_bytes=3,
    )
    assert first.head == b"%PDF-"
    assert first.size == len(payload)
    assert not first.already_present
    assert (test_settings.documents_dir / first.relative_path).read_bytes() == payload
    assert not list(test_settings.processing_dir.glob("*.part"))
    second = store.save_stream(
        io.BytesIO(payload),
        max_bytes=test_settings.max_upload_bytes,
        chunk_bytes=len(payload),
    )
    assert second.already_present
    with pytest.raises(ValidationError):
        store.save_stream(io.BytesIO(payload), max_bytes=len(payload) - 1, chunk_bytes=len(payload))
