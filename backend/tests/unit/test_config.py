from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import PROJECT_ROOT, Settings


def make_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "_env_file": None,
        "postgres_password": "p@ss/word",
        "jwt_secret": "unit-test-secret-not-a-real-secret-1234567890",
    }
    values.update(overrides)
    return Settings(**values)


def test_database_url_encodes_credentials() -> None:
    settings = make_settings(postgres_user="rag user", postgres_host="127.0.0.1", postgres_db="rag")
    assert settings.database_url == (
        "postgresql+psycopg://rag+user:p%40ss%2Fword@127.0.0.1:5432/rag"
    )


def test_max_upload_bytes_uses_megabytes() -> None:
    assert make_settings(max_upload_mb=7).max_upload_bytes == 7 * 1024 * 1024


def test_invalid_chunk_overlap_is_rejected() -> None:
    with pytest.raises(ValidationError, match="CHUNK_OVERLAP_CHARS"):
        make_settings(chunk_size_chars=100, chunk_overlap_chars=100)


def test_llm_models_url_is_normalised() -> None:
    assert make_settings(llm_base_url="http://ollama:11434/v1/").llm_models_url == (
        "http://ollama:11434/v1/models"
    )


def test_trusted_proxy_networks_parses_ips_and_cidrs() -> None:
    settings = make_settings(trusted_proxy_ips=" 127.0.0.1 , 10.0.0.0/8,::1 ")

    assert [str(network) for network in settings.trusted_proxy_networks] == [
        "127.0.0.1/32",
        "10.0.0.0/8",
        "::1/128",
    ]


def test_trusted_proxy_networks_is_empty_by_default() -> None:
    assert make_settings().trusted_proxy_networks == ()


def test_local_document_directory_resolves_against_the_project_root() -> None:
    settings = make_settings(lda_documents_dir="./data/LDA_documents")

    assert settings.lda_documents_dir == (PROJECT_ROOT / "data/LDA_documents").resolve()


def test_public_chat_kb_ids_parse_and_reject_invalid() -> None:
    import uuid

    first, second = uuid.uuid4(), uuid.uuid4()
    parsed = make_settings(public_chat_kb_ids=f"{first}, {second}").public_chat_kb_id_list
    assert parsed == (first, second)
    assert make_settings(public_chat_kb_ids="").public_chat_kb_id_list == ()
    with pytest.raises(ValidationError, match="PUBLIC_CHAT_KB_IDS"):
        make_settings(public_chat_kb_ids="not-a-uuid")


def test_invalid_trusted_proxy_entry_is_rejected() -> None:
    with pytest.raises(ValidationError, match="TRUSTED_PROXY_IPS"):
        make_settings(trusted_proxy_ips="127.0.0.1,not-an-ip")
