"""D-070: destructive tests must fail closed on non-test databases."""

from __future__ import annotations

import pytest

from tests.db_safety import (
    UnsafeTestDatabaseError,
    is_disposable_database_name,
    require_disposable_database,
)


@pytest.mark.parametrize("name", ["rag_test", "test_rag", "RAG_TEST", "test_rag_eval", " my_test "])
def test_disposable_names_are_allowed(name: str) -> None:
    assert is_disposable_database_name(name)
    require_disposable_database(name)


@pytest.mark.parametrize(
    "name", ["rag", "postgres", "rag_test_backup", "ragtest", "rag_evidence", "", "   "]
)
def test_real_database_names_are_rejected(name: str) -> None:
    assert not is_disposable_database_name(name)
    with pytest.raises(UnsafeTestDatabaseError, match="not explicitly test-only"):
        require_disposable_database(name)
