"""Assessment Arena (spec §33) + 7-level progression (spec §69).

The arena grades *reasoning*, not only the selected choice: a defensible architecture with weak
justification scores lower than a good choice with strong, source-connected reasoning.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_or_create_user
from ..mastery import engine as mastery_engine
from ..models import BloomLevel, MasteryState, User
from ..retrieval.embeddings import tokenize

router = APIRouter(prefix="/assessment", tags=["assessment"])

# A design-and-defend scenario grounded in the capstone assessment notebooks.
ARENA_SCENARIOS = [
    {
        "id": "defend-public-classifier",
        "title": "Defend a public image classifier",
        "workload": "You expose an image classifier as a public API that returns only the top-1 "
                    "label. Attackers can query it freely. Choose the strongest defense posture and "
                    "defend your reasoning.",
        "choices": [
            {"key": "rate_limit_monitor", "label": "Rate-limit + query monitoring + adversarial training"},
            {"key": "distillation", "label": "Defensive distillation only"},
            {"key": "hide_scores", "label": "Hide probabilities; return only labels"},
            {"key": "nothing", "label": "No defense; classifiers are robust by default"},
        ],
        "best": "rate_limit_monitor",
        "acceptable": ["rate_limit_monitor"],
        "rubric_key_points": [
            "label-only still allows decision-based attacks like hopskipjump",
            "adversarial training gives genuine robustness at a clean accuracy cost",
            "rate limiting and monitoring raise the query cost of black-box attacks",
            "defensive distillation is gradient masking and was broken by carlini wagner",
        ],
        "choice_feedback": {
            "hide_scores": "Hiding scores only downgrades score-based attacks (SimBA) to decision-"
                           "based ones (HopSkipJump) — it does not stop evasion.",
            "distillation": "Defensive distillation is gradient masking; C&W defeats it.",
            "nothing": "Undefended classifiers are highly vulnerable to both white- and black-box evasion.",
        },
        "source_refs": [
            {"source_type": "notebook", "file": "1_assessment_intro.ipynb"},
            {"source_type": "notebook", "file": "2_evasion-closed-box.ipynb"},
        ],
        "concept_slugs": ["closed-box-attack", "hopskipjump", "adversarial-training",
                          "defensive-distillation"],
    },
    {
        "id": "serving-privacy",
        "title": "Reduce privacy leakage from a deployed model",
        "workload": "Your model is suspected of leaking training-set membership. Choose the most "
                    "effective mitigation and justify it.",
        "choices": [
            {"key": "dp_regularize", "label": "Differential privacy + reduce overfitting"},
            {"key": "hide_conf", "label": "Round/hide confidence scores only"},
            {"key": "bigger_model", "label": "Use a bigger model"},
            {"key": "ignore", "label": "Membership inference isn't a real risk"},
        ],
        "best": "dp_regularize",
        "acceptable": ["dp_regularize"],
        "rubric_key_points": [
            "membership inference is driven by the train test confidence gap",
            "differential privacy provably bounds attacker advantage",
            "reducing overfitting reduces leakage",
            "hiding confidence is a weak partial mitigation",
        ],
        "choice_feedback": {
            "hide_conf": "Obscuring confidence is a weak, partial mitigation; label-only attacks remain.",
            "bigger_model": "Larger models can memorize more and leak more, not less.",
            "ignore": "Membership inference is a demonstrated, measurable privacy risk.",
        },
        "source_refs": [
            {"source_type": "notebook", "file": "1_inversion_and_membership_inference.ipynb"},
            {"source_type": "notebook", "file": "5_inversion_assessment.ipynb"},
        ],
        "concept_slugs": ["membership-inference", "overfitting-leakage"],
    },
]


@router.get("/arena")
def arena() -> dict:
    return {"scenarios": [
        {k: v for k, v in s.items() if k not in ("best", "acceptable", "rubric_key_points", "choice_feedback")}
        for s in ARENA_SCENARIOS
    ]}


class ArenaSubmit(BaseModel):
    scenario_id: str
    choice: str
    justification: str = ""


@router.post("/arena/submit")
def submit_arena(
    req: ArenaSubmit,
    db: Session = Depends(get_db),
    user: User = Depends(get_or_create_user),
) -> dict:
    scenario = next((s for s in ARENA_SCENARIOS if s["id"] == req.scenario_id), None)
    if not scenario:
        return {"error": "scenario not found"}

    choice_ok = req.choice in scenario["acceptable"]
    said = set(tokenize(req.justification))
    key_points = scenario["rubric_key_points"]
    matched = [kp for kp in key_points if len(set(tokenize(kp)) & said) / max(1, len(set(tokenize(kp)))) >= 0.5]
    reasoning_score = len(matched) / len(key_points) if key_points else 0.0

    # Grade reasoning, not only the choice (spec §33): 40% choice, 60% justification.
    total = 0.4 * (1.0 if choice_ok else 0.0) + 0.6 * reasoning_score

    for slug in scenario["concept_slugs"]:
        mastery_engine.record_evidence(db, user.id, slug, kind="design_defend",
                                       quality=total, detail=f"arena:{scenario['id']}")
    db.commit()

    return {
        "choice_correct": choice_ok,
        "reasoning_score": round(reasoning_score, 3),
        "total_score": round(total, 3),
        "matched_points": matched,
        "missing_points": [kp for kp in key_points if kp not in matched],
        "choice_feedback": scenario["choice_feedback"].get(req.choice, "Reasonable, but justify it fully."),
        "best_choice": scenario["best"],
        "source_refs": scenario["source_refs"],
        "evidence_type": "COURSE_SOURCE",
    }


@router.get("/levels")
def levels(db: Session = Depends(get_db), user: User = Depends(get_or_create_user)) -> dict:
    """7-level progression status based on best Bloom evidence across concepts."""
    states = list(db.scalars(select(MasteryState).where(MasteryState.user_id == user.id)))
    best_bloom = max((s.best_bloom for s in states), default=0)
    avg_mastery = round(sum(s.mastery for s in states) / len(states), 3) if states else 0.0
    level_defs = [
        (1, "Recall"), (2, "Explain"), (3, "Predict"), (4, "Diagnose"),
        (5, "Optimize"), (6, "Design"), (7, "Defend"),
    ]
    return {
        "levels": [{"level": lv, "name": name, "reached": best_bloom >= lv} for lv, name in level_defs],
        "current_level": best_bloom,
        "avg_mastery": avg_mastery,
        "note": "Full mastery requires transfer beyond recall (predict, diagnose, design, defend).",
    }
