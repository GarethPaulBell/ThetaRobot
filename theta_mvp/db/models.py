from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from theta_mvp.db.session import Base

JSONVariant = JSON().with_variant(JSONB, "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(200))
    password_hash: Mapped[str] = mapped_column(Text())
    role: Mapped[str] = mapped_column(String(32), default="operator")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    created_runs: Mapped[list["Run"]] = relationship(
        back_populates="created_by",
        foreign_keys="Run.created_by_id",
    )
    finalised_runs: Mapped[list["Run"]] = relationship(
        back_populates="finalised_by",
        foreign_keys="Run.finalised_by_id",
    )


class Run(Base):
    __tablename__ = "runs"

    run_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    project_name: Mapped[str] = mapped_column(String(200), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    created_by_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    problem_input_hash: Mapped[str] = mapped_column(String(128), index=True)
    request_payload: Mapped[dict[str, Any]] = mapped_column(JSONVariant)
    report_payload: Mapped[dict[str, Any]] = mapped_column(JSONVariant)
    feasible_count: Mapped[int] = mapped_column(Integer)
    recommendation_strength: Mapped[str] = mapped_column(String(64))
    finalised: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    finalised_by_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    finalised_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    operator_note: Mapped[str | None] = mapped_column(Text(), nullable=True)

    created_by: Mapped[User] = relationship(back_populates="created_runs", foreign_keys=[created_by_id])
    finalised_by: Mapped[User | None] = relationship(
        back_populates="finalised_runs",
        foreign_keys=[finalised_by_id],
    )


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, index=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.id"), nullable=True, index=True)
    run_id: Mapped[str | None] = mapped_column(ForeignKey("runs.run_id"), nullable=True, index=True)
    level: Mapped[str] = mapped_column(String(24))
    event_type: Mapped[str] = mapped_column(String(120), index=True)
    message: Mapped[str] = mapped_column(Text())
    context: Mapped[dict[str, Any]] = mapped_column(JSONVariant, default=dict)
