"""Fail-closed guard against destructive tests on non-test databases (D-070)."""

from __future__ import annotations

TEST_DATABASE_PREFIX = "test_"
TEST_DATABASE_SUFFIX = "_test"


class UnsafeTestDatabaseError(RuntimeError):
    """Raised when a destructive test would run against a non-disposable database."""


def is_disposable_database_name(name: str) -> bool:
    """Return True only for names that are explicitly test-only."""
    normalized = name.strip().lower()
    return bool(normalized) and (
        normalized.startswith(TEST_DATABASE_PREFIX) or normalized.endswith(TEST_DATABASE_SUFFIX)
    )


def require_disposable_database(name: str) -> None:
    """Abort unless the configured database is explicitly disposable.

    The test suite truncates every table in the database selected by
    ``POSTGRES_DB``. A single stray run against a development or evidence
    database destroys real data (D-070), so this must fail closed with no
    override.
    """
    if not is_disposable_database_name(name):
        raise UnsafeTestDatabaseError(
            f"Refusing to run destructive tests against database {name!r}: it is not "
            "explicitly test-only. Point POSTGRES_DB at a dedicated disposable database "
            "whose name ends with '_test' (for example rag_test) or starts with 'test_'."
        )


__all__ = [
    "UnsafeTestDatabaseError",
    "is_disposable_database_name",
    "require_disposable_database",
]
