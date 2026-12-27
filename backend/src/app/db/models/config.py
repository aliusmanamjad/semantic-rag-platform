from __future__ import annotations

import uuid

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class ConfigOverride(TimestampMixin, Base):
    """Legacy persisted RAG configuration overrides.

    Effective chunking, retrieval and embedding values now come only from
    environment-backed Settings, and the ineffective write endpoint has been
    removed. This table is retained until a future schema decision authorizes
    dropping it; no runtime read or write path uses it.
    """

    __tablename__ = "config_overrides"

    key: Mapped[str] = mapped_column(String(120), primary_key=True)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    updated_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    # `updated_at` is provided by TimestampMixin.
