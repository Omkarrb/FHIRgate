"""SQLAlchemy ORM models for ingested messages, validation runs, and defects."""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import JSON, ForeignKey, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class Message(Base):
    __tablename__ = "messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    trigger_event: Mapped[str | None] = mapped_column(default=None)
    raw: Mapped[str] = mapped_column(Text)
    received_at: Mapped[datetime] = mapped_column(default=_utcnow)

    runs: Mapped[list[ValidationRun]] = relationship(
        back_populates="message", cascade="all, delete-orphan"
    )


class ValidationRun(Base):
    __tablename__ = "validation_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    message_id: Mapped[int] = mapped_column(ForeignKey("messages.id"))
    verdict: Mapped[str]
    blocking: Mapped[int] = mapped_column(default=0)
    warnings: Mapped[int] = mapped_column(default=0)
    information: Mapped[int] = mapped_column(default=0)
    bundle: Mapped[dict] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)

    message: Mapped[Message] = relationship(back_populates="runs")
    defects: Mapped[list[Defect]] = relationship(
        back_populates="run", cascade="all, delete-orphan", order_by="Defect.id"
    )


class Defect(Base):
    __tablename__ = "defects"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey("validation_runs.id"))
    severity: Mapped[str]
    code: Mapped[str | None] = mapped_column(default=None)
    message: Mapped[str | None] = mapped_column(Text, default=None)
    location: Mapped[str | None] = mapped_column(Text, default=None)
    explanation: Mapped[str | None] = mapped_column(Text, default=None)
    suggested_fix: Mapped[str | None] = mapped_column(Text, default=None)

    run: Mapped[ValidationRun] = relationship(back_populates="defects")
