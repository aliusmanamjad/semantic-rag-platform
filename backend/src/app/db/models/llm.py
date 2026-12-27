"""LLM model registry: endpoints selectable per user role and knowledge base."""

from __future__ import annotations

import uuid

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Index, String, Text, text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin, UUIDPrimaryKeyMixin

LLM_ROLES = ("admin", "reviewer", "user", "public", "api")
LLM_KINDS = ("local", "cloud")


class LlmModel(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One OpenAI-compatible endpoint an administrator can assign."""

    __tablename__ = "llm_models"

    label: Mapped[str] = mapped_column(String(120), nullable=False, unique=True)
    kind: Mapped[str] = mapped_column(String(16), nullable=False)
    base_url: Mapped[str] = mapped_column(String(300), nullable=False)
    model: Mapped[str] = mapped_column(String(160), nullable=False)
    # Recoverable by design (it must be sent to the provider); never serialized.
    api_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )

    __table_args__ = (CheckConstraint("kind in ('local', 'cloud')", name="llm_models_kind"),)


class LlmAssignment(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Binds one model to a role, optionally narrowed to a knowledge base."""

    __tablename__ = "llm_assignments"

    llm_model_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("llm_models.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role: Mapped[str] = mapped_column(String(16), nullable=False)
    kb_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("knowledge_bases.id", ondelete="CASCADE"), nullable=True, index=True
    )
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # Exactly one active assignment per (role, KB) group answers the chat; the
    # others stay listed as shadowed alternatives an admin can activate.
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    __table_args__ = (
        CheckConstraint(
            "role in ('admin', 'reviewer', 'user', 'public', 'api')",
            name="llm_assignments_role",
        ),
        # One row per model/role/KB triple; a KB may serve many models and a
        # model many KBs. NULL kb_id needs its own partial index (NULLs differ).
        Index(
            "uq_llm_assignments_model_role_kb",
            "llm_model_id",
            "role",
            "kb_id",
            unique=True,
            postgresql_where=text("kb_id IS NOT NULL"),
        ),
        Index(
            "uq_llm_assignments_model_role_global",
            "llm_model_id",
            "role",
            unique=True,
            postgresql_where=text("kb_id IS NULL"),
        ),
        Index(
            "uq_llm_assignments_active_role_kb",
            "role",
            "kb_id",
            unique=True,
            postgresql_where=text("is_active AND kb_id IS NOT NULL"),
        ),
        Index(
            "uq_llm_assignments_active_role_global",
            "role",
            unique=True,
            postgresql_where=text("is_active AND kb_id IS NULL"),
        ),
    )
