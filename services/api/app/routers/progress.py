"""Home dashboard (spec §57) + session resume (spec §72) + cost governance (spec §74)."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_or_create_user
from ..mastery import engine as mastery_engine
from ..models import (
    Concept,
    Lesson,
    MasteryState,
    ProviderTrace,
    Question,
    QuestionAttempt,
    User,
)
from ..review import fsrs

router = APIRouter(prefix="/progress", tags=["progress"])


@router.get("/home")
def home(db: Session = Depends(get_db), user: User = Depends(get_or_create_user)) -> dict:
    concepts = list(db.scalars(select(Concept).order_by(Concept.order_index)))
    mastery = {m.concept_slug: m for m in db.scalars(
        select(MasteryState).where(MasteryState.user_id == user.id))}

    heatmap, strong, weak, misconceptions = [], [], [], set()
    total_mastery = 0.0
    for c in concepts:
        ms = mastery.get(c.slug)
        score = ms.mastery if ms else 0.0
        total_mastery += score
        cell = {"concept_slug": c.slug, "name": c.name, "family": c.family,
                "mastery": round(score, 3), "twin_slug": c.twin_slug}
        heatmap.append(cell)
        if ms and ms.misconception_tags:
            misconceptions.update(ms.misconception_tags)
    overall = round(total_mastery / len(concepts), 3) if concepts else 0.0
    ranked = sorted(heatmap, key=lambda x: x["mastery"])
    weak = [h for h in ranked if h["mastery"] < 0.5][:5]
    strong = [h for h in reversed(ranked) if h["mastery"] > 0.6][:5]

    due = fsrs.due_items(db, user.id)
    attempts = db.scalar(select(func.count(QuestionAttempt.id)).where(
        QuestionAttempt.user_id == user.id)) or 0

    # Assessment readiness: fraction of assessed concepts above a bar, weighted by confidence.
    assessed = [m for m in mastery.values() if m.attempts > 0]
    readiness = round(
        sum(min(m.mastery, m.confidence) for m in assessed) / len(concepts), 3
    ) if concepts else 0.0

    plan = _todays_plan(db, user, weak, due, concepts)

    return {
        "learner": user.display_name,
        "onboarded": user.onboarded,
        "overall_mastery": overall,
        "assessment_readiness": readiness,
        "concept_heatmap": heatmap,
        "strongest": strong,
        "weakest": weak,
        "misconception_count": len(misconceptions),
        "misconceptions": sorted(misconceptions),
        "reviews_due_today": len(due),
        "attempts": attempts,
        "todays_30_minute_plan": plan,
        "answers": {
            "what_do_i_know": strong[:3],
            "what_am_i_forgetting": [{"concept_slug": d.concept_slug} for d in due[:3]],
            "what_should_i_learn_next": weak[:3],
        },
    }


def _todays_plan(db: Session, user: User, weak: list[dict], due, concepts) -> list[dict]:
    plan = []
    if due:
        plan.append({"minutes": 8, "activity": "review",
                     "detail": f"Clear {min(len(due), 15)} spaced-repetition reviews."})
    concept_map = {c.slug: c for c in concepts}
    for w in weak[:2]:
        c = concept_map.get(w["concept_slug"])
        plan.append({"minutes": 10, "activity": "lesson+twin" if c and c.twin_slug else "lesson",
                     "concept_slug": w["concept_slug"], "twin_slug": c.twin_slug if c else None,
                     "detail": f"Active lesson on {w['name']}."})
    if not plan:
        plan.append({"minutes": 15, "activity": "diagnostic",
                     "detail": "Take the diagnostic to personalize your path."})
    return plan


@router.get("/resume")
def resume(db: Session = Depends(get_db), user: User = Depends(get_or_create_user)) -> dict:
    ctx = user.last_active_context or {}
    weakest = db.scalar(
        select(MasteryState).where(MasteryState.user_id == user.id, MasteryState.attempts > 0)
        .order_by(MasteryState.mastery))
    concept = db.scalar(select(Concept).where(Concept.slug == weakest.concept_slug)) if weakest else None
    message = "Welcome! Start with the diagnostic to personalize your path."
    if ctx.get("last_concept") and concept:
        message = (f"Last time you were working on {ctx.get('last_concept')}. Your weaker area is "
                   f"explaining {concept.name}.")
    elif concept:
        message = f"Your weakest concept right now is {concept.name}. Want to strengthen it?"
    return {"message": message, "resume_context": ctx,
            "suggested_concept": concept.slug if concept else None}


@router.get("/cost")
def cost(db: Session = Depends(get_db), user: User = Depends(get_or_create_user)) -> dict:
    traces = list(db.scalars(select(ProviderTrace)))
    by_provider: dict[str, dict] = {}
    total_in = total_out = 0
    total_cost = 0.0
    for t in traces:
        row = by_provider.setdefault(t.provider, {"calls": 0, "input_tokens": 0,
                                                   "output_tokens": 0, "cost_usd": 0.0})
        row["calls"] += 1
        row["input_tokens"] += t.input_tokens
        row["output_tokens"] += t.output_tokens
        row["cost_usd"] = round(row["cost_usd"] + t.cost_usd, 4)
        total_in += t.input_tokens
        total_out += t.output_tokens
        total_cost += t.cost_usd
    return {
        "by_provider": by_provider,
        "total_input_tokens": total_in,
        "total_output_tokens": total_out,
        "total_cost_usd": round(total_cost, 4),
        "budget_tokens": None,
    }
