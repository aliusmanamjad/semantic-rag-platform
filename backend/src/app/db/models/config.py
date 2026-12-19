from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class ConfigOverride(TimestampMixin, Base):
    """Admin-persisted overrides for runtime RAG configuration.

    Values stored here take precedence over environment-backed settings for the
    keys they cover. Only a small, safe subset of configuration is overridable
    at runtime: chunk size, chunk overlap, and retrieval top-k. Embedding model
    and dimension are intentionally excluded because they are baked into the
    vector column type at import time and require a migration plus reprocessing.
    """

    __tablename__ = "config_overrides"

    key: Mapped[str] = mapped_column(String(120), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # `updated_at` is provided by TimestampMixin.
