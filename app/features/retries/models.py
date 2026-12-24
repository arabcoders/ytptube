from __future__ import annotations

from datetime import datetime  # noqa: TC003

from sqlalchemy import JSON, Boolean, ForeignKey, Index, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.features.core.models import Base, UTCDateTime, utcnow


class RetryRuleModel(Base):
    __tablename__ = "retry_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(Text, unique=True)
    description: Mapped[str] = mapped_column(Text, default="")
    extractor: Mapped[str] = mapped_column(Text, default="")
    pattern: Mapped[str] = mapped_column(Text)
    regex: Mapped[bool] = mapped_column(Boolean, default=False)
    delays: Mapped[list[int]] = mapped_column(JSON, default=list)
    attempts: Mapped[int | None] = mapped_column(Integer)
    fresh: Mapped[bool | None] = mapped_column(Boolean)
    priority: Mapped[int] = mapped_column(Integer, default=0)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(UTCDateTime, default=utcnow, onupdate=utcnow)


class ConditionRetryRule(Base):
    __tablename__ = "condition_retry_rules"
    __table_args__ = (Index("ix_condition_retry_rules_rule", "retry_rule_id"),)

    condition_id: Mapped[int] = mapped_column(ForeignKey("conditions.id", ondelete="CASCADE"), primary_key=True)
    retry_rule_id: Mapped[int] = mapped_column(ForeignKey("retry_rules.id", ondelete="RESTRICT"), primary_key=True)
