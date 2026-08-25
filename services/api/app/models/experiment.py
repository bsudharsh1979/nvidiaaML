"""Imported real-experiment + evidence-artifact models."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Experiment(Base):
    """An imported real attack/telemetry result. Stored as ACTUAL_RUN, never overwritten."""

    __tablename__ = "experiments"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    name: Mapped[str] = mapped_column(String(256))
    kind: Mapped[str] = mapped_column(String(64), default="attack_run", index=True)
    source_format: Mapped[str] = mapped_column(String(32), default="json")  # json|csv|art|prometheus
    # Structured, normalized metrics (attack success rate, queries, L2, fidelity, etc.).
    metrics: Mapped[dict] = mapped_column(JSON, default=dict)
    # Metadata used for confounder detection (model, precision, dataset, budget...).
    metadata_: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
    raw: Mapped[dict] = mapped_column(JSON, default=dict)  # original, untouched payload
    evidence_type: Mapped[str] = mapped_column(String(32), default="ACTUAL_RUN")
    notes: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)


class EvidenceArtifact(Base):
    """A generic pointer to evidence backing a claim (used by the content-integrity checks)."""

    __tablename__ = "evidence_artifacts"

    id: Mapped[int] = mapped_column(primary_key=True)
    claim: Mapped[str] = mapped_column(Text)
    evidence_type: Mapped[str] = mapped_column(String(32), default="COURSE_SOURCE")
    refs: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)
