"""Global search + span lookup."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..db import get_db
from ..resolve import resolve_span
from ..retrieval.search import hybrid_search

router = APIRouter(tags=["search"])


@router.get("/search")
def search(q: str = Query(..., min_length=2), limit: int = 8, db: Session = Depends(get_db)) -> dict:
    hits = hybrid_search(db, q, limit=limit)
    return {
        "query": q,
        "results": [
            {
                "span_id": h.span.id,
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


@router.get("/spans/{span_id}")
def get_span(span_id: str, db: Session = Depends(get_db)) -> dict:
    s = resolve_span(db, span_id)
    return {
        "id": s.id,
        "text": s.text,
        "kind": s.kind,
        "section": s.section,
        "evidence_type": s.evidence_type,
        "provenance": s.provenance(),
        "artifact_id": s.artifact_id,
    }
