"""Sources: artifact list, notebook studio (cells), provenance jump, hybrid search."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..ids import STALE_SOURCE
from ..models import NotebookCell, SourceArtifact, SourceSpan
from ..resolve import resolve_artifact, resolve_span
from ..retrieval.search import hybrid_search

router = APIRouter(prefix="/sources", tags=["sources"])


@router.get("")
def list_sources(db: Session = Depends(get_db)) -> dict:
    artifacts = list(db.scalars(select(SourceArtifact).order_by(SourceArtifact.order_index)))
    by_module: dict[str, list] = {}
    for a in artifacts:
        by_module.setdefault(a.module or "General", []).append({
            "id": a.id, "filename": a.filename, "title": a.title,
            "source_type": a.source_type, "module": a.module,
            "cell_count": len(a.cells), "span_count": len(a.spans),
        })
    return {"modules": by_module, "total": len(artifacts)}


@router.get("/artifact/{artifact_id}")
def get_artifact_legacy(artifact_id: str, db: Session = Depends(get_db)) -> dict:
    return get_source(artifact_id, db)


@router.get("/span")
def get_span(
    file: str = Query(...),
    cell_index: int | None = None,
    page: int | None = None,
    db: Session = Depends(get_db),
) -> dict:
    """Provenance jump target used by 'View Source'."""
    stmt = select(SourceSpan).where(SourceSpan.filename == file)
    if cell_index is not None:
        stmt = stmt.where(SourceSpan.cell_index == cell_index)
    if page is not None:
        stmt = stmt.where(SourceSpan.page == page)
    spans = list(db.scalars(stmt))
    if not spans:
        raise HTTPException(404, "span not found")
    artifact = db.get(SourceArtifact, spans[0].artifact_id)
    return {
        "artifact_id": artifact.id if artifact else None,
        "file": file,
        "cell_index": cell_index,
        "page": page,
        "spans": [{"kind": s.kind, "section": s.section, "text": s.text,
                   "evidence_type": s.evidence_type} for s in spans],
    }


@router.get("/search")
def search(
    q: str = Query(..., min_length=2),
    limit: int = 8,
    kinds: str | None = None,
    db: Session = Depends(get_db),
) -> dict:
    kind_list = [k.strip() for k in kinds.split(",")] if kinds else None
    hits = hybrid_search(db, q, kinds=kind_list, limit=limit)
    return {
        "query": q,
        "results": [
            {
                "text": h.span.text[:500],
                "score": round(h.score, 3),
                "lexical": round(h.lexical, 3),
                "semantic": round(h.semantic, 3),
                "provenance": h.span.provenance(),
                "kind": h.span.kind,
                "evidence_type": h.span.evidence_type,
            }
            for h in hits
        ],
    }


@router.get("/{artifact_id}")
def get_source(artifact_id: str, db: Session = Depends(get_db)) -> dict:
    try:
        a = resolve_artifact(db, artifact_id)
    except HTTPException:
        raise HTTPException(404, STALE_SOURCE)
    cells = sorted(a.cells, key=lambda c: c.cell_index)
    return {
        "id": a.id, "filename": a.filename, "title": a.title, "module": a.module,
        "source_type": a.source_type, "relative_path": a.relative_path,
        "cells": [
            {
                "id": c.id, "cell_index": c.cell_index, "cell_type": c.cell_type, "section": c.section,
                "source": c.source, "outputs": c.outputs,
                "has_stored_output": c.has_stored_output, "signals": c.signals,
            }
            for c in cells
        ],
        "span_count": len(a.spans),
    }
