"""Practice endpoints: browse the Q&A bank, get a practice set, submit + grade with 'why wrong',
mastery update, and automatic review-card creation on misses."""
from __future__ import annotations

import time

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_or_create_user
from ..mastery import engine as mastery_engine
from ..models import MasteryState, Misconception, Question, QuestionAttempt, User
from ..questions.grading import build_why_wrong, grade
from ..review import fsrs

router = APIRouter(prefix="/questions", tags=["questions"])

# Which mastery-evidence kind a question type demonstrates.
QTYPE_EVIDENCE = {
    "mcq": "recall", "multi_select": "recall", "sequence": "recall",
    "short_answer": "explain", "free_response": "explain", "explain_back": "explain",
    "prediction": "predict", "metric_diagnosis": "diagnose", "troubleshooting": "diagnose",
    "code_interpretation": "explain", "architecture": "apply", "fill_fixme": "apply",
}


def _public(q: Question, *, reveal: bool = False) -> dict:
    data = {
        "id": q.id, "external_id": q.external_id, "module": q.module, "qtype": q.qtype,
        "bloom": q.bloom, "difficulty": q.difficulty, "prompt": q.prompt, "options": q.options,
        "concept_slugs": q.concept_slugs, "source_refs": q.source_refs,
        "evidence_type": q.evidence_type,
    }
    if reveal:
        data["answer"] = q.answer
        data["explanation"] = q.explanation
    return data


@router.get("")
def list_questions(
    module: str | None = None,
    concept: str | None = None,
    qtype: str | None = None,
    limit: int = 20,
    db: Session = Depends(get_db),
) -> dict:
    stmt = select(Question).where(Question.validated == True)  # noqa: E712
    if module:
        stmt = stmt.where(Question.module == module)
    if qtype:
        stmt = stmt.where(Question.qtype == qtype)
    questions = list(db.scalars(stmt.limit(limit)))
    if concept:
        questions = [q for q in questions if concept in (q.concept_slugs or [])]
    return {"questions": [_public(q) for q in questions], "count": len(questions)}


@router.get("/stats")
def question_stats(db: Session = Depends(get_db)) -> dict:
    total = db.scalar(select(func.count(Question.id))) or 0
    by_module = db.execute(
        select(Question.module, func.count(Question.id)).group_by(Question.module)).all()
    by_type = db.execute(
        select(Question.qtype, func.count(Question.id)).group_by(Question.qtype)).all()
    return {
        "total": total,
        "by_module": {m: c for m, c in by_module},
        "by_type": {t: c for t, c in by_type},
    }


@router.get("/practice")
def practice_set(
    module: str | None = None,
    concept: str | None = None,
    limit: int = 8,
    db: Session = Depends(get_db),
    user: User = Depends(get_or_create_user),
) -> dict:
    """Adaptive-ish practice: prioritize weak concepts, mix question types."""
    stmt = select(Question).where(Question.validated == True)  # noqa: E712
    if module:
        stmt = stmt.where(Question.module == module)
    questions = list(db.scalars(stmt))
    if concept:
        questions = [q for q in questions if concept in (q.concept_slugs or [])]

    mastery = {m.concept_slug: m.mastery for m in db.scalars(
        select(MasteryState).where(MasteryState.user_id == user.id))}

    def weakness(q: Question) -> float:
        cs = q.concept_slugs or []
        if not cs:
            return 0.5
        return 1.0 - min(mastery.get(c, 0.0) for c in cs)

    questions.sort(key=weakness, reverse=True)
    return {"questions": [_public(q) for q in questions[:limit]], "count": min(limit, len(questions))}


class SubmitRequest(BaseModel):
    response: dict
    hints_used: int = 0
    latency_ms: int = 0


@router.post("/{question_id}/submit")
def submit(
    question_id: int,
    req: SubmitRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_or_create_user),
) -> dict:
    q = db.get(Question, question_id)
    if not q:
        raise HTTPException(404, "question not found")

    result = grade(q, req.response)
    result["submitted"] = req.response

    attempt = QuestionAttempt(
        user_id=user.id, question_id=q.id, response=req.response,
        correct=result["correct"], score=result["score"], hints_used=req.hints_used,
        latency_ms=req.latency_ms, detected_misconceptions=result["detected_misconceptions"],
    )
    db.add(attempt)

    # Mastery evidence for each associated concept.
    kind = QTYPE_EVIDENCE.get(q.qtype, "recall")
    for slug in q.concept_slugs or []:
        ms = mastery_engine.record_evidence(
            db, user.id, slug, kind=kind, quality=result["score"], hints_used=req.hints_used,
            detail=f"question {q.external_id}")
        # Tag detected misconceptions on the concept.
        if result["detected_misconceptions"]:
            tags = set(ms.misconception_tags or []) | set(result["detected_misconceptions"])
            ms.misconception_tags = sorted(tags)

    # On a miss, ensure a spaced-repetition card exists + schedule as 'again'.
    if not result["correct"]:
        for slug in q.concept_slugs or []:
            card = fsrs.ensure_card(db, user.id, slug, reason="wrong_answer", question_id=q.id)
            fsrs.review(card, grade=1)

    # Build the 'Why am I wrong?' payload for misses.
    why_wrong = None
    if not result["correct"]:
        mc_map = {m.slug: {"belief": m.belief, "distinction": m.distinction,
                           "correction": m.correction,
                           "discriminating_question": m.discriminating_question}
                  for m in db.scalars(select(Misconception))}
        why_wrong = build_why_wrong(q, result, mc_map)

    db.commit()

    return {
        "correct": result["correct"],
        "score": result["score"],
        "explanation": q.explanation,
        "correct_answer": result.get("correct_answer"),
        "matched": result.get("matched"),
        "missing": result.get("missing"),
        "detected_misconceptions": result["detected_misconceptions"],
        "why_wrong": why_wrong,
        "source_refs": q.source_refs,
        "evidence_type": q.evidence_type,
    }
