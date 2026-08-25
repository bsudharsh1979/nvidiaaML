"""Spaced-repetition review endpoints (FSRS)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_or_create_user
from ..mastery import engine as mastery_engine
from ..models import Concept, Question, ReviewItem, User
from ..review import fsrs

router = APIRouter(prefix="/review", tags=["review"])


@router.get("/due")
def due(db: Session = Depends(get_db), user: User = Depends(get_or_create_user)) -> dict:
    items = fsrs.due_items(db, user.id)
    concepts = {c.slug: c for c in db.scalars(select(Concept))}
    out = []
    for it in items:
        c = concepts.get(it.concept_slug)
        question = db.get(Question, it.question_id) if it.question_id else None
        out.append({
            "id": it.id, "concept_slug": it.concept_slug,
            "concept_name": c.name if c else it.concept_slug,
            "reason": it.reason, "reps": it.reps, "lapses": it.lapses,
            "prompt": c.short_definition if c else "",
            "question": {"id": question.id, "prompt": question.prompt,
                         "options": question.options, "qtype": question.qtype}
            if question else None,
        })
    return {"due": out, "count": len(out)}


class GradeRequest(BaseModel):
    grade: int  # 1 again, 2 hard, 3 good, 4 easy


@router.post("/{item_id}/grade")
def grade_review(
    item_id: int,
    req: GradeRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_or_create_user),
) -> dict:
    item = db.get(ReviewItem, item_id)
    if not item or item.user_id != user.id:
        raise HTTPException(404, "review item not found")
    fsrs.review(item, req.grade)
    # A successful review is recall evidence; a lapse is weak evidence.
    quality = {1: 0.0, 2: 0.5, 3: 0.8, 4: 1.0}[max(1, min(4, req.grade))]
    mastery_engine.record_evidence(db, user.id, item.concept_slug, kind="recall",
                                   quality=quality, detail="spaced review")
    db.commit()
    return {"status": "scheduled", "next_due": item.due.isoformat(),
            "stability": round(item.stability, 3), "reps": item.reps}
