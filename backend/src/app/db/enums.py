from __future__ import annotations

from enum import StrEnum

from sqlalchemy import Enum as SAEnum

from rag.domain.enums import (
    DecisionOutcome,
    DocumentStatus,
    DuplicateLevel,
    DuplicateStatus,
    JobStatus,
    JobStep,
    PageClass,
)


class UserRole(StrEnum):
    ADMIN = "admin"
    REVIEWER = "reviewer"
    USER = "user"


STAFF_ROLES: frozenset[UserRole] = frozenset({UserRole.ADMIN, UserRole.REVIEWER})


class KBAccessLevel(StrEnum):
    PRIVATE = "private"
    AUTHENTICATED = "authenticated"
    PUBLIC = "public"


class MessageRole(StrEnum):
    USER = "USER"
    ASSISTANT = "ASSISTANT"


class MessageStatus(StrEnum):
    COMPLETE = "COMPLETE"
    INCOMPLETE = "INCOMPLETE"
    FAILED = "FAILED"


def db_enum(enum_type: type[StrEnum], length: int = 32) -> SAEnum:
    """Build a portable SQL enum backed by a VARCHAR CHECK constraint."""
    return SAEnum(
        enum_type,
        native_enum=False,
        create_constraint=True,
        length=length,
        values_callable=lambda values: [str(member.value) for member in values],
    )


__all__ = [
    "DecisionOutcome",
    "DocumentStatus",
    "DuplicateLevel",
    "DuplicateStatus",
    "JobStatus",
    "JobStep",
    "KBAccessLevel",
    "MessageRole",
    "MessageStatus",
    "PageClass",
    "STAFF_ROLES",
    "UserRole",
    "db_enum",
]
