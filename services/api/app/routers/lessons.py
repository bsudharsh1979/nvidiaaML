"""Active-lesson endpoints (EXPLAIN -> PREDICT -> ... -> MASTERY)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Concept, Lesson

router = APIRouter(prefix="/lessons", tags=["lessons"])


@router.get("")
def list_lessons(db: Session = Depends(get_db)) -> dict:
    lessons = list(db.scalars(select(Lesson).order_by(Lesson.order_index)))
    return {"lessons": [
        {"slug": l.slug, "module": l.module, "title": l.title, "summary": l.summary,
         "concept_slugs": l.concept_slugs, "twin_slug": l.twin_slug,
         "step_count": len(l.steps or [])} for l in lessons]}


@router.get("/{slug}")
def get_lesson(slug: str, db: Session = Depends(get_db)) -> dict:
    lesson = db.scalar(select(Lesson).where(Lesson.slug == slug))
    if not lesson:
        raise HTTPException(404, "lesson not found")
    concepts = {c.slug: c for c in db.scalars(select(Concept))}
    concept_cards = [
        {"slug": s, "name": concepts[s].name, "short_definition": concepts[s].short_definition,
         "twin_slug": concepts[s].twin_slug}
        for s in (lesson.concept_slugs or []) if s in concepts
    ]
    return {
        "slug": lesson.slug, "module": lesson.module, "title": lesson.title,
        "summary": lesson.summary, "twin_slug": lesson.twin_slug,
        "steps": lesson.steps, "concepts": concept_cards,
    }
