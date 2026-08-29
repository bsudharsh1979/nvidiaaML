"""Notebook Studio + audio lecture walkthroughs."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..ids import STALE_NOTEBOOK
from ..models import Concept, SourceArtifact
from ..resolve import resolve_artifact
from ..walkthrough.builder import build_walkthrough
from ..walkthrough.frames import frame_for
from ..walkthrough.insights import cell_insights

router = APIRouter(prefix="/notebooks", tags=["notebooks"])


def _serialize_cell(filename: str, c, frame: dict) -> dict:
    insights = c.insights if c.insights else cell_insights(filename, {
        "section": c.section, "source": c.source, "cell_type": c.cell_type,
        "signals": c.signals, "has_stored_output": c.has_stored_output,
    }, frame)
    sensitive = (c.signals or {}).get("contains_sensitive_commands") or []
    return {
        "id": c.id,
        "cell_index": c.cell_index,
        "cell_type": c.cell_type,
        "section": c.section,
        "source": c.source,
        "outputs": c.outputs,
        "has_stored_output": c.has_stored_output,
        "output_evidence_type": "COURSE_SOURCE" if c.has_stored_output else None,
        "expected_evidence_type": "EXPECTED_RESULT",
        "signals": c.signals,
        "insights": insights,
        "never_execute": bool(sensitive),
        "never_execute_banner": (
            f"never_execute: this cell mentions {', '.join(sensitive)}. "
            "It is parsed and displayed only — never run by this platform."
            if sensitive else None
        ),
    }


@router.get("")
def list_notebooks(db: Session = Depends(get_db)) -> dict:
    arts = list(db.scalars(
        select(SourceArtifact).where(SourceArtifact.source_type == "notebook")
        .order_by(SourceArtifact.order_index, SourceArtifact.filename)
    ))
    return {
        "notebooks": [
            {
                "id": a.id,
                "filename": a.filename,
                "title": a.title,
                "module": a.module,
                "cell_count": len(a.cells),
            }
            for a in arts
        ],
        "total": len(arts),
    }


@router.get("/{notebook_id}/walkthrough")
def walkthrough(
    notebook_id: str,
    depth: str = Query("simple"),
    db: Session = Depends(get_db),
) -> dict:
    depth = "expert" if depth == "expert" else "simple"
    art = resolve_artifact(db, notebook_id, notebook_only=True)
    cells = sorted(art.cells, key=lambda c: c.cell_index)
    if not cells:
        raise HTTPException(404, STALE_NOTEBOOK)
    frame = frame_for(art.filename)
    slugs = frame.get("concept_slugs") or []
    concepts = list(db.scalars(select(Concept).where(Concept.slug.in_(slugs)))) if slugs else []
    # Also allow any concept if frame listed none.
    if not concepts and slugs:
        concepts = list(db.scalars(select(Concept)))
    return build_walkthrough(art, cells, concepts, depth=depth)


@router.get("/{notebook_id}")
def get_notebook(notebook_id: str, db: Session = Depends(get_db)) -> dict:
    art = resolve_artifact(db, notebook_id, notebook_only=True)
    cells = sorted(art.cells, key=lambda c: c.cell_index)
    frame = frame_for(art.filename)
    return {
        "id": art.id,
        "filename": art.filename,
        "title": art.title,
        "module": art.module,
        "source_type": art.source_type,
        "cell_count": len(cells),
        "business_impact": frame.get("business_impact"),
        "cells": [_serialize_cell(art.filename, c, frame) for c in cells],
    }
