"""Adaptive first-run diagnostic (spec §16): spans modules, then produces a mastery heatmap
and a recommended next-30-minutes plan."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_or_create_user
from ..mastery import engine as mastery_engine
from ..models import Concept, MasteryState, Question, User
from ..questions.grading import grade
from ..review import fsrs

router = APIRouter(prefix="/diagnostic", tags=["diagnostic"])

# Concepts the diagnostic must probe (breadth across the course).
DIAGNOSTIC_CONCEPTS = [
    "adversarial-example", "open-box-attack", "closed-box-attack", "carlini-wagner",
    "hopskipjump", "model-extraction", "fidelity-vs-accuracy", "model-inversion",
    "membership-inference", "data-poisoning", "witches-brew", "prompt-injection",
    "llm-data-extraction", "adversarial-training", "attack-optimization",
]


@router.get("")
def get_diagnostic(limit: int = 12, db: Session = Depends(get_db)) -> dict:
    """One question per targeted concept where available, prioritizing recall/predict items."""
    questions = list(db.scalars(select(Question).where(Question.validated == True)))  # noqa: E712
    chosen: list[Question] = []
    used_concepts: set[str] = set()
    for target in DIAGNOSTIC_CONCEPTS:
        for q in questions:
            if target in (q.concept_slugs or []) and q.id not in {c.id for c in chosen}:
                chosen.append(q)
                used_concepts.add(target)
                break
        if len(chosen) >= limit:
            break
    return {
        "questions": [
            {"id": q.id, "prompt": q.prompt, "options": q.options, "qtype": q.qtype,
             "concept_slugs": q.concept_slugs, "module": q.module}
            for q in chosen[:limit]
        ],
        "covers_concepts": sorted(used_concepts),
    }


class DiagnosticSubmit(BaseModel):
    answers: list[dict]  # [{question_id, response}]


@router.post("/submit")
def submit_diagnostic(
    req: DiagnosticSubmit,
    db: Session = Depends(get_db),
    user: User = Depends(get_or_create_user),
) -> dict:
    concepts = {c.slug: c for c in db.scalars(select(Concept))}
    per_concept: dict[str, list[float]] = {}
    for a in req.answers:
        q = db.get(Question, a.get("question_id"))
        if not q:
            continue
        result = grade(q, a.get("response", {}))
        for slug in q.concept_slugs or []:
            per_concept.setdefault(slug, []).append(result["score"])
            mastery_engine.record_evidence(db, user.id, slug, kind="recall",
                                           quality=result["score"], detail="diagnostic")
            if result["score"] < 0.5:
                card = fsrs.ensure_card(db, user.id, slug, reason="diagnostic_gap", question_id=q.id)
                fsrs.review(card, grade=1)

    user.onboarded = True
    db.commit()

    heatmap = []
    for slug, scores in per_concept.items():
        c = concepts.get(slug)
        avg = sum(scores) / len(scores)
        heatmap.append({"concept_slug": slug, "name": c.name if c else slug,
                        "family": c.family if c else "", "score": round(avg, 3)})
    heatmap.sort(key=lambda x: x["score"])

    weakest = [h for h in heatmap if h["score"] < 0.6][:4]
    plan = _thirty_minute_plan(weakest, concepts)
    return {"heatmap": heatmap, "weakest": weakest, "recommended_30_minutes": plan}


def _thirty_minute_plan(weakest: list[dict], concepts: dict) -> list[dict]:
    if not weakest:
        return [{"minutes": 30, "activity": "assessment",
                 "detail": "You look solid across the board — try the Assessment Arena."}]
    plan = []
    budget = 30
    for w in weakest:
        c = concepts.get(w["concept_slug"])
        mins = min(10, budget)
        plan.append({
            "minutes": mins,
            "activity": "lesson+twin" if c and c.twin_slug else "lesson",
            "concept_slug": w["concept_slug"],
            "detail": f"Study {w['name']}" + (f" and run the {c.twin_slug} twin." if c and c.twin_slug else "."),
            "twin_slug": c.twin_slug if c else None,
        })
        budget -= mins
        if budget <= 0:
            break
    return plan
