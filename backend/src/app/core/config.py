from __future__ import annotations

import uuid
from functools import lru_cache
from ipaddress import IPv4Network, IPv6Network, ip_network
from pathlib import Path
from typing import Literal
from urllib.parse import quote_plus

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from rag.domain.answer import AnswerConfig
from rag.domain.chunking import ChunkConfig
from rag.domain.dedupe import DuplicateConfig
from rag.domain.embedding import EmbeddingConfig
from rag.domain.llm import LlmConfig
from rag.domain.processing import ExtractionConfig
from rag.domain.retrieval import RetrievalConfig
from rag.prompts import load_prompt

LogLevel = Literal["CRITICAL", "ERROR", "WARNING", "INFO", "DEBUG"]
PROJECT_ROOT = Path(__file__).resolve().parents[4]
ROOT_ENV_FILE = PROJECT_ROOT / ".env"
PATH_FIELDS = (
    "documents_dir",
    "inbox_dir",
    "lda_documents_dir",
    "processing_dir",
    "processed_dir",
    "rejected_dir",
    "failed_dir",
    "extracted_dir",
    "ocr_dir",
    "hf_home",
)


class Settings(BaseSettings):
    """Single application settings object populated only from the environment."""

    model_config = SettingsConfigDict(
        env_file=[".env", ROOT_ENV_FILE],
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_env: Literal["development", "production"] = "development"
    log_level: LogLevel = "INFO"
    # `celery` runs steps on the worker queue; `inline` drains them on one
    # background thread inside the API (single-node / local runs).
    processing_mode: Literal["celery", "inline"] = "celery"

    postgres_host: str = "localhost"
    postgres_port: int = Field(default=5432, ge=1, le=65535)
    postgres_db: str = "rag"
    postgres_user: str = "rag"
    postgres_password: str = Field(min_length=1)
    postgres_connect_timeout_sec: int = Field(default=5, gt=0)

    redis_url: str = "redis://localhost:6379/0"
    celery_broker_url: str = "redis://localhost:6379/1"
    celery_result_backend: str = "redis://localhost:6379/2"

    jwt_secret: str = Field(min_length=32)
    jwt_audience: str = "semantic-rag-api"
    jwt_issuer: str = "semantic-rag-platform"
    access_token_ttl_min: int = Field(default=15, gt=0)
    refresh_token_ttl_days: int = Field(default=14, gt=0)
    public_session_ttl_hours: int = Field(default=24, gt=0)
    password_min_length: int = Field(default=12, ge=8)
    password_hash_time_cost: int = Field(default=3, ge=1)
    password_hash_memory_cost_kib: int = Field(default=65_536, ge=8_192)
    password_hash_parallelism: int = Field(default=2, ge=1, le=16)
    cookie_secure: bool = False
    cors_origins: str = ""
    trust_proxy_headers: bool = False
    # Comma-separated IPs/CIDRs of immediate peers allowed to set X-Forwarded-*.
    # Empty means no peer is trusted, even when TRUST_PROXY_HEADERS is enabled.
    trusted_proxy_ips: str = ""

    documents_dir: Path = Path("./data/documents")
    inbox_dir: Path = Path("./data/documents/inbox")
    lda_documents_dir: Path = Path("./data/LDA_documents")
    processing_dir: Path = Path("./data/documents/processing")
    processed_dir: Path = Path("./data/documents/processed")
    rejected_dir: Path = Path("./data/documents/rejected")
    failed_dir: Path = Path("./data/documents/failed")
    extracted_dir: Path = Path("./data/extracted")
    ocr_dir: Path = Path("./data/ocr")
    max_upload_mb: int = Field(default=50, gt=0)
    upload_chunk_kb: int = Field(default=1024, gt=0)
    max_pdf_pages: int = Field(default=500, gt=0)
    inbox_scan_interval_sec: int = Field(default=0, ge=0)
    inbox_min_file_age_sec: int = Field(default=10, ge=0)
    inbox_default_kb_name: str = "Inbox"

    ocr_enabled: bool = True
    ocr_languages: str = "eng"
    ocr_jobs: int = Field(default=1, gt=0)
    ocr_timeout_sec: float = Field(default=300, gt=0)
    min_chars_per_page: int = Field(default=25, ge=0)
    max_replacement_char_ratio: float = Field(default=0.02, ge=0, le=1)
    min_alnum_ratio: float = Field(default=0.2, ge=0, le=1)
    image_coverage_ocr_ratio: float = Field(default=0.6, ge=0, le=1)

    near_dup_jaccard_threshold: float = Field(default=0.85, ge=0, le=1)
    near_dup_shingle_words: int = Field(default=5, gt=0)
    near_dup_minhash_perms: int = Field(default=128, gt=0)

    chunk_size_chars: int = Field(default=1000, gt=0)
    chunk_overlap_chars: int = Field(default=150, ge=0)
    # Pipe-separated split order; `\n` is a newline and `\s` is a literal space.
    chunk_separators: str = r"\n\n|\n|. |\s"

    embedding_provider: str = "sentence_transformers"
    embedding_model: str = "intfloat/multilingual-e5-small"
    embedding_dim: int = Field(default=384, gt=0)
    embedding_batch_size: int = Field(default=32, gt=0)
    embedding_device: str = "cpu"
    embedding_query_prefix: str = "query: "
    embedding_passage_prefix: str = "passage: "
    embedding_max_attempts: int = Field(default=3, ge=1)
    hf_home: Path = Path("./.cache/huggingface")

    retrieval_top_k: int = Field(default=5, gt=0)
    retrieval_min_score: float = Field(default=0.83, ge=0, le=1)
    keyword_search_enabled: bool = True
    # Per-question top_k/min_score tuning for short, vague and very long questions.
    adaptive_retrieval_enabled: bool = False
    rerank_enabled: bool = False
    rerank_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    rerank_top_n: int = Field(default=5, gt=0)
    # Cross-encoder logit floor: below it the evidence is considered unrelated.
    rerank_min_score: float = 0.0
    # Semicolon-separated synonym groups, members pipe-separated, e.g.
    # "pergola|paragola|pargola;sunshade|sun shade|chhajja". Used to widen both
    # the lexical and the embedding query; empty disables expansion.
    query_synonyms: str = ""
    # Per-question fan-out: the question plus its 'or' alternatives and a
    # stopword-free variant are retrieved independently and fused (RRF).
    retrieval_fanout_max: int = Field(default=4, gt=0)
    # Candidate depth kept for the reranker; only used when RERANK_ENABLED.
    retrieval_recall_k: int = Field(default=50, gt=0)
    hnsw_ef_search: int = Field(default=64, gt=0)
    context_max_chars: int = Field(default=6000, gt=0)
    chat_history_turns: int = Field(default=6, ge=0)
    chat_active_window_min: int = Field(default=30, gt=0)

    llm_provider: str = "openai_compatible"
    llm_base_url: str = "http://localhost:11434/v1"
    llm_model: str = "qwen3:8b"
    llm_api_key: str = ""
    llm_temperature: float = Field(default=0.1, ge=0, le=2)
    llm_max_tokens: int = Field(default=800, gt=0)
    llm_timeout_sec: float = Field(default=60, gt=0)
    llm_max_attempts: int = Field(default=3, ge=1)
    # Optional OpenAI-compatible reasoning_effort. "none" disables Qwen3 thinking,
    # which Ollama's /v1 endpoint otherwise keeps enabled even for think=false.
    llm_reasoning_effort: Literal["none", "low", "medium", "high"] | None = None

    rag_prompt_version: str = Field(default="v1", min_length=1)
    rag_followup_rewrite_enabled: bool = True
    # Strict guardrails: drop uncited or unsupported sentences from the answer.
    rag_strict_citations: bool = True
    rag_citation_support_threshold: float = Field(default=0.3, ge=0, le=1)
    # Multi-step critique & revision: draft, re-check against the evidence, revise.
    rag_critique_enabled: bool = False
    # Temporary UAT/presentation: bounded self-review loop (1 draft + up to N revisions).
    rag_review_max_loops: int = Field(default=1, ge=1, le=3)
    chat_default_title: str = Field(default="New chat", min_length=1)
    chat_title_max_chars: int = Field(default=60, gt=0)
    chat_max_question_chars: int = Field(default=8_000, gt=0)
    chat_max_history_chars: int = Field(default=12_000, gt=0)

    public_chat_enabled: bool = False
    # Comma-separated KB ids the public chatbot may read; empty = every public KB.
    public_chat_kb_ids: str = ""
    # Repeated questions become FAQs once asked this many times.
    faq_min_hits: int = Field(default=3, ge=1)
    # Semantic answer cache (Redis); entries are scoped to the exact evidence set.
    semantic_cache_enabled: bool = True
    semantic_cache_threshold: float = Field(default=0.95, ge=0, le=1)
    semantic_cache_max_entries: int = Field(default=200, gt=0)
    semantic_cache_ttl_sec: int = Field(default=86_400, gt=0)
    public_rate_limit: str = "10/minute"
    auth_rate_limit: str = "5/minute"
    api_rate_limit: str = "60/minute"
    admin_recent_activity_limit: int = Field(default=10, gt=0)

    @model_validator(mode="after")
    def validate_chunk_overlap(self) -> Settings:
        if self.chunk_overlap_chars >= self.chunk_size_chars:
            raise ValueError("CHUNK_OVERLAP_CHARS must be smaller than CHUNK_SIZE_CHARS")
        return self

    @model_validator(mode="after")
    def validate_chunk_separators(self) -> Settings:
        if not any(token for token in self.chunk_separators.split("|")):
            raise ValueError("CHUNK_SEPARATORS must contain at least one separator")
        return self

    @model_validator(mode="after")
    def resolve_project_paths(self) -> Settings:
        for field in PATH_FIELDS:
            path: Path = getattr(self, field)
            if not path.is_absolute():
                setattr(self, field, (PROJECT_ROOT / path).resolve())
        return self

    @field_validator("app_env", mode="before")
    @classmethod
    def lower_app_env(cls, value: object) -> object:
        return value.lower() if isinstance(value, str) else value

    @field_validator("llm_reasoning_effort", mode="before")
    @classmethod
    def normalize_reasoning_effort(cls, value: object) -> object:
        if isinstance(value, str):
            normalized = value.strip().lower()
            return normalized or None
        return value

    @field_validator("trusted_proxy_ips")
    @classmethod
    def validate_trusted_proxy_ips(cls, value: str) -> str:
        for raw in value.split(","):
            entry = raw.strip()
            if not entry:
                continue
            try:
                ip_network(entry, strict=False)
            except ValueError as exc:
                raise ValueError(f"TRUSTED_PROXY_IPS contains an invalid entry: {entry}") from exc
        return value

    @field_validator("public_chat_kb_ids")
    @classmethod
    def validate_public_chat_kb_ids(cls, value: str) -> str:
        for raw in value.split(","):
            entry = raw.strip()
            if entry:
                try:
                    uuid.UUID(entry)
                except ValueError as exc:
                    raise ValueError(
                        f"PUBLIC_CHAT_KB_IDS contains an invalid entry: {entry}"
                    ) from exc
        return value

    @property
    def public_chat_kb_id_list(self) -> tuple[uuid.UUID, ...]:
        return tuple(
            uuid.UUID(raw.strip()) for raw in self.public_chat_kb_ids.split(",") if raw.strip()
        )

    @property
    def database_url(self) -> str:
        user = quote_plus(self.postgres_user)
        password = quote_plus(self.postgres_password)
        return (
            f"postgresql+psycopg://{user}:{password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def extraction_config(self) -> ExtractionConfig:
        return ExtractionConfig(
            min_chars_per_page=self.min_chars_per_page,
            max_replacement_char_ratio=self.max_replacement_char_ratio,
            min_alnum_ratio=self.min_alnum_ratio,
            image_coverage_ocr_ratio=self.image_coverage_ocr_ratio,
            max_pages=self.max_pdf_pages,
            ocr_enabled=self.ocr_enabled,
        )

    @property
    def dedupe_config(self) -> DuplicateConfig:
        return DuplicateConfig(
            jaccard_threshold=self.near_dup_jaccard_threshold,
            shingle_words=self.near_dup_shingle_words,
            minhash_perms=self.near_dup_minhash_perms,
        )

    @property
    def chunk_config(self) -> ChunkConfig:
        separators = tuple(
            token.replace("\\n", "\n").replace("\\s", " ")
            for token in self.chunk_separators.split("|")
            if token
        )
        return ChunkConfig(
            size=self.chunk_size_chars,
            overlap=self.chunk_overlap_chars,
            separators=separators,
        )

    @property
    def embedding_config(self) -> EmbeddingConfig:
        return EmbeddingConfig(
            model_id=self.embedding_model,
            dimension=self.embedding_dim,
            batch_size=self.embedding_batch_size,
            device=self.embedding_device,
            query_prefix=self.embedding_query_prefix,
            passage_prefix=self.embedding_passage_prefix,
        )

    @property
    def retrieval_config(self) -> RetrievalConfig:
        return RetrievalConfig(
            top_k=self.retrieval_top_k,
            min_score=self.retrieval_min_score,
            ef_search=self.hnsw_ef_search,
            context_max_chars=self.context_max_chars,
        )

    @property
    def llm_config(self) -> LlmConfig:
        return LlmConfig(
            model_id=self.llm_model,
            temperature=self.llm_temperature,
            max_tokens=self.llm_max_tokens,
        )

    @property
    def answer_config(self) -> AnswerConfig:
        version = self.rag_prompt_version
        return AnswerConfig(
            answer_prompt=load_prompt(f"answer-{version}.txt"),
            no_answer_prompt=load_prompt(f"no-answer-{version}.txt"),
            rewrite_prompt=load_prompt(f"rewrite-{version}.txt"),
            context_max_chars=self.context_max_chars,
            history_turns=self.chat_history_turns,
            rewrite_enabled=self.rag_followup_rewrite_enabled,
            strict_citations=self.rag_strict_citations,
            citation_support_threshold=self.rag_citation_support_threshold,
            critique_enabled=self.rag_critique_enabled,
            critique_prompt=load_prompt(f"revise-{version}.txt"),
            review_max_loops=self.rag_review_max_loops,
        )

    @property
    def query_synonym_groups(self) -> tuple[tuple[str, ...], ...]:
        groups: list[tuple[str, ...]] = []
        for group in self.query_synonyms.split(";"):
            members = tuple(member.strip() for member in group.split("|") if member.strip())
            if len(members) > 1:
                groups.append(members)
        return tuple(groups)

    @property
    def cors_origin_list(self) -> tuple[str, ...]:
        return tuple(origin.strip() for origin in self.cors_origins.split(",") if origin.strip())

    @property
    def trusted_proxy_networks(self) -> tuple[IPv4Network | IPv6Network, ...]:
        networks: list[IPv4Network | IPv6Network] = []
        for raw in self.trusted_proxy_ips.split(","):
            entry = raw.strip()
            if entry:
                networks.append(ip_network(entry, strict=False))
        return tuple(networks)

    @property
    def llm_models_url(self) -> str:
        return f"{self.llm_base_url.rstrip('/')}/models"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return the cached, immutable settings instance."""
    return Settings()
