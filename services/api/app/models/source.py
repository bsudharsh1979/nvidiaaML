"""Source-material models: courses, artifacts, notebook cells, spans, provenance."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Course(Base):
    __tablename__ = "courses"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(256))
    provider: Mapped[str] = mapped_column(String(128), default="NVIDIA")
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)

    artifacts: Mapped[list["SourceArtifact"]] = relationship(
        back_populates="course", cascade="all, delete-orphan"
    )


class SourceArtifact(Base):
    """A single source file: a notebook, a PDF, a PPTX, or a script."""

    __tablename__ = "source_artifacts"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    source_type: Mapped[str] = mapped_column(String(32), index=True)
    filename: Mapped[str] = mapped_column(String(256), index=True)
    relative_path: Mapped[str] = mapped_column(String(512))
    title: Mapped[str] = mapped_column(String(256), default="")
    module: Mapped[str] = mapped_column(String(128), default="", index=True)
    order_index: Mapped[int] = mapped_column(Integer, default=0)
    content_hash: Mapped[str] = mapped_column(String(64), default="")
    meta: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)

    course: Mapped["Course"] = relationship(back_populates="artifacts")
    cells: Mapped[list["NotebookCell"]] = relationship(
        back_populates="artifact", cascade="all, delete-orphan"
    )
    spans: Mapped[list["SourceSpan"]] = relationship(
        back_populates="artifact", cascade="all, delete-orphan"
    )

    __table_args__ = (UniqueConstraint("course_id", "relative_path", name="uq_artifact_path"),)


class NotebookCell(Base):
    """A single notebook cell, preserved verbatim (never executed)."""

    __tablename__ = "notebook_cells"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    artifact_id: Mapped[str] = mapped_column(
        ForeignKey("source_artifacts.id", ondelete="CASCADE"), index=True
    )
    cell_index: Mapped[int] = mapped_column(Integer, index=True)
    cell_type: Mapped[str] = mapped_column(String(16))
    source: Mapped[str] = mapped_column(Text, default="")
    outputs: Mapped[list] = mapped_column(JSON, default=list)
    has_stored_output: Mapped[bool] = mapped_column(default=False)
    execution_count: Mapped[int | None] = mapped_column(Integer, nullable=True)
    section: Mapped[str] = mapped_column(String(256), default="")
    # Extracted signals: shell commands, yaml/json, k8s manifests, headings, references.
    signals: Mapped[dict] = mapped_column(JSON, default=dict)
    insights: Mapped[dict] = mapped_column(JSON, default=dict)

    artifact: Mapped["SourceArtifact"] = relationship(back_populates="cells")


class SourceSpan(Base):
    """A retrievable, citable chunk of source text with provenance and an embedding.

    This is the unit that RAG retrieves and that "View Source" jumps to.
    """

    __tablename__ = "source_spans"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    artifact_id: Mapped[str] = mapped_column(
        ForeignKey("source_artifacts.id", ondelete="CASCADE"), index=True
    )
    course_id: Mapped[int] = mapped_column(ForeignKey("courses.id", ondelete="CASCADE"), index=True)
    # Provenance pointer (spec §4): notebook+cell_index or pdf+page etc.
    source_type: Mapped[str] = mapped_column(String(32), index=True)
    filename: Mapped[str] = mapped_column(String(256), index=True)
    cell_index: Mapped[int | None] = mapped_column(Integer, nullable=True)
    page: Mapped[int | None] = mapped_column(Integer, nullable=True)
    kind: Mapped[str] = mapped_column(String(16), default="markdown")  # markdown|code|output|text
    section: Mapped[str] = mapped_column(String(256), default="")
    text: Mapped[str] = mapped_column(Text, default="")
    token_estimate: Mapped[int] = mapped_column(Integer, default=0)
    evidence_type: Mapped[str] = mapped_column(String(32), default="COURSE_SOURCE")
    embedding: Mapped[list | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)

    artifact: Mapped["SourceArtifact"] = relationship(back_populates="spans")

    def provenance(self) -> dict:
        prov: dict = {"source_type": self.source_type, "file": self.filename}
        if self.cell_index is not None:
            prov["cell_index"] = self.cell_index
        if self.page is not None:
            prov["page"] = self.page
        if self.section:
            prov["section"] = self.section
        return prov
