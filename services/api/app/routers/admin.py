"""Admin/build endpoints: ingest sources, seed content, load questions, content-integrity."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..ingestion.pipeline import ingest_all
from ..models import Concept, Question, SourceSpan
from ..questions.loader import load_questions
from ..seed.loader import seed_all

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/ingest")
def run_ingest(db: Session = Depends(get_db)) -> dict:
    return ingest_all(db)


@router.post("/seed")
def run_seed(db: Session = Depends(get_db)) -> dict:
    return seed_all(db)


@router.post("/load-questions")
def run_load_questions(db: Session = Depends(get_db)) -> dict:
    return load_questions(db)


@router.post("/bootstrap")
def bootstrap(db: Session = Depends(get_db)) -> dict:
    """One call to ingest -> seed -> load questions (used by the setup script)."""
    ingest = ingest_all(db)
    seed = seed_all(db)
    questions = load_questions(db)
    return {"ingest": ingest, "seed": seed, "questions": questions}


@router.get("/content-integrity")
def content_integrity(db: Session = Depends(get_db)) -> dict:
    """Content Integrity Dashboard (spec §68): sourced vs unsupported vs awaiting validation."""
    concepts = list(db.scalars(select(Concept)))
    sourced = [c.slug for c in concepts if c.source_refs]
    unsupported = [c.slug for c in concepts if not c.source_refs]

    total_q = db.scalar(select(func.count(Question.id))) or 0
    q_with_source = db.scalar(
        select(func.count(Question.id)).where(Question.source_refs != [])) or 0
    q_validated = db.scalar(
        select(func.count(Question.id)).where(Question.validated == True)) or 0  # noqa: E712

    spans = db.scalar(select(func.count(SourceSpan.id))) or 0
    return {
        "concepts": {
            "total": len(concepts),
            "sourced": len(sourced),
            "unsupported": unsupported,
        },
        "questions": {
            "total": total_q,
            "with_source_provenance": q_with_source,
            "validated": q_validated,
            "awaiting_validation": total_q - q_validated,
        },
        "source_spans": spans,
        "evidence_note": "Every concept and question should trace to a COURSE_SOURCE reference.",
    }
