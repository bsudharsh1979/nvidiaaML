"""Digital-twin (attack/defense simulator) models."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DigitalTwin(Base):
    __tablename__ = "digital_twins"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(256))
    subtitle: Mapped[str] = mapped_column(String(256), default="")
    family: Mapped[str] = mapped_column(String(64), default="", index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    concept_slugs: Mapped[list] = mapped_column(JSON, default=list)
    # Declarative control schema consumed by both the web UI and the engine.
    controls: Mapped[list] = mapped_column(JSON, default=list)
    metrics: Mapped[list] = mapped_column(JSON, default=list)
    presets: Mapped[list] = mapped_column(JSON, default=list)
    teaching_notes: Mapped[str] = mapped_column(Text, default="")
    predict_prompt: Mapped[str] = mapped_column(Text, default="")
    source_refs: Mapped[list] = mapped_column(JSON, default=list)
    order_index: Mapped[int] = mapped_column(Integer, default=0)


class TwinRun(Base):
    __tablename__ = "twin_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    twin_slug: Mapped[str] = mapped_column(String(128), index=True)
    inputs: Mapped[dict] = mapped_column(JSON, default=dict)
    outputs: Mapped[dict] = mapped_column(JSON, default=dict)
    evidence_type: Mapped[str] = mapped_column(String(32), default="SIMULATED_RESULT")
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)
