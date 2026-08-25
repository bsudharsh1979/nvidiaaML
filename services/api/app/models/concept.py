"""Knowledge-graph models: concepts, edges, learning objectives, lessons, misconceptions."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Concept(Base):
    __tablename__ = "concepts"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(256))
    family: Mapped[str] = mapped_column(String(128), default="", index=True)
    aliases: Mapped[list] = mapped_column(JSON, default=list)
    short_definition: Mapped[str] = mapped_column(Text, default="")
    # Three learning depths (spec §9).
    explain_school: Mapped[str] = mapped_column(Text, default="")
    explain_engineer: Mapped[str] = mapped_column(Text, default="")
    explain_research: Mapped[str] = mapped_column(Text, default="")
    analogy: Mapped[str] = mapped_column(Text, default="")
    common_misconceptions: Mapped[list] = mapped_column(JSON, default=list)
    # Provenance: which source spans/notebooks support this concept.
    source_refs: Mapped[list] = mapped_column(JSON, default=list)
    twin_slug: Mapped[str | None] = mapped_column(String(128), nullable=True)
    embedding: Mapped[list | None] = mapped_column(JSON, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)

    out_edges: Mapped[list["ConceptEdge"]] = relationship(
        foreign_keys="ConceptEdge.source_id",
        back_populates="source",
        cascade="all, delete-orphan",
    )


class ConceptEdge(Base):
    __tablename__ = "concept_edges"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("concepts.id", ondelete="CASCADE"), index=True)
    target_id: Mapped[int] = mapped_column(ForeignKey("concepts.id", ondelete="CASCADE"), index=True)
    relation: Mapped[str] = mapped_column(String(48), index=True)
    note: Mapped[str] = mapped_column(Text, default="")

    source: Mapped["Concept"] = relationship(foreign_keys=[source_id], back_populates="out_edges")
    target: Mapped["Concept"] = relationship(foreign_keys=[target_id])

    __table_args__ = (
        UniqueConstraint("source_id", "target_id", "relation", name="uq_edge"),
    )


class LearningObjective(Base):
    __tablename__ = "learning_objectives"

    id: Mapped[int] = mapped_column(primary_key=True)
    module: Mapped[str] = mapped_column(String(128), index=True)
    text: Mapped[str] = mapped_column(Text)
    concept_slugs: Mapped[list] = mapped_column(JSON, default=list)
    source_refs: Mapped[list] = mapped_column(JSON, default=list)


class Lesson(Base):
    """An active lesson following EXPLAIN -> PREDICT -> EXPERIMENT -> ... -> MASTERY."""

    __tablename__ = "lessons"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    module: Mapped[str] = mapped_column(String(128), index=True)
    title: Mapped[str] = mapped_column(String(256))
    summary: Mapped[str] = mapped_column(Text, default="")
    concept_slugs: Mapped[list] = mapped_column(JSON, default=list)
    twin_slug: Mapped[str | None] = mapped_column(String(128), nullable=True)
    # Ordered steps; each step declares a kind (explain|predict|experiment|observe|explain_back|
    # diagnose|practice) plus content and optional twin scenario / question ids.
    steps: Mapped[list] = mapped_column(JSON, default=list)
    source_refs: Mapped[list] = mapped_column(JSON, default=list)
    order_index: Mapped[int] = mapped_column(Integer, default=0)


class Misconception(Base):
    __tablename__ = "misconceptions"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(256))
    confuses: Mapped[list] = mapped_column(JSON, default=list)  # [conceptA, conceptB]
    belief: Mapped[str] = mapped_column(Text, default="")        # what the learner probably believes
    distinction: Mapped[str] = mapped_column(Text, default="")   # the missing distinction
    correction: Mapped[str] = mapped_column(Text, default="")    # simple correction
    discriminating_question: Mapped[str] = mapped_column(Text, default="")
    source_refs: Mapped[list] = mapped_column(JSON, default=list)
