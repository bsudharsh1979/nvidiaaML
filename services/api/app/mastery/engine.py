"""Explainable mastery model (spec §14).

Mastery is evidence-weighted, not view-based. Each interaction contributes an evidence event
(kind, quality, weight); mastery is a recency-weighted, sophistication-weighted aggregate that
we can fully explain back to the learner. Viewing content contributes almost nothing.
"""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import EVIDENCE_WEIGHT, MasteryState

# Map an evidence kind -> the Bloom level it demonstrates.
KIND_BLOOM = {
    "viewed": 0, "recognition": 1, "recall": 1, "explain": 2, "predict": 3,
    "diagnose": 4, "apply": 5, "design_defend": 7, "teach_back": 4,
}


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def get_or_create(db: Session, user_id: int, concept_slug: str) -> MasteryState:
    ms = db.scalar(
        select(MasteryState).where(
            MasteryState.user_id == user_id, MasteryState.concept_slug == concept_slug
        )
    )
    if not ms:
        ms = MasteryState(user_id=user_id, concept_slug=concept_slug)
        db.add(ms)
        db.flush()
    return ms


def record_evidence(
    db: Session,
    user_id: int,
    concept_slug: str,
    *,
    kind: str,
    quality: float,
    hints_used: int = 0,
    detail: str = "",
) -> MasteryState:
    """Record one evidence event and recompute the explainable mastery estimate.

    quality is 0..1 (e.g. correctness or graded free-response quality).
    """
    ms = get_or_create(db, user_id, concept_slug)
    quality = max(0.0, min(1.0, quality))
    weight = EVIDENCE_WEIGHT.get(kind, 0.1)
    bloom = KIND_BLOOM.get(kind, 1)

    # Hints reduce the credited quality.
    credited = quality * (1.0 - 0.15 * min(hints_used, 3))

    event = {
        "ts": _utcnow().isoformat(),
        "kind": kind,
        "quality": round(quality, 3),
        "credited": round(credited, 3),
        "weight": weight,
        "bloom": bloom,
        "hints_used": hints_used,
        "detail": detail[:200],
    }
    log = list(ms.evidence_log or [])
    log.append(event)
    ms.evidence_log = log[-50:]  # keep bounded

    ms.attempts += 1
    if quality >= 0.6:
        ms.correct_attempts += 1
    ms.hints_used += hints_used
    ms.best_bloom = max(ms.best_bloom, bloom if quality >= 0.6 else 0)
    ms.last_reviewed = _utcnow()

    ms.mastery = _recompute_mastery(log)
    ms.confidence = _recompute_confidence(log)
    db.flush()
    return ms


def _recompute_mastery(log: list[dict]) -> float:
    """Recency- and sophistication-weighted average of credited evidence.

    More recent and higher-Bloom evidence dominates. Purely viewing barely moves the needle.
    """
    if not log:
        return 0.0
    num = den = 0.0
    n = len(log)
    for idx, e in enumerate(log):
        recency = 0.5 + 0.5 * ((idx + 1) / n)  # newer events weigh up to 2x older ones
        w = e["weight"] * recency
        num += w * e["credited"]
        den += w
    return round(num / den, 4) if den else 0.0


def _recompute_confidence(log: list[dict]) -> float:
    """Confidence = how much *sophisticated, corroborating* evidence exists."""
    if not log:
        return 0.0
    sophistication = sum(e["weight"] for e in log if e["credited"] >= 0.6)
    diversity = len({e["kind"] for e in log if e["credited"] >= 0.6})
    conf = 1 - pow(2.71828, -(0.6 * sophistication + 0.3 * diversity))
    return round(max(0.0, min(1.0, conf)), 4)


def explain(ms: MasteryState) -> dict:
    """Human-readable breakdown of *why* mastery is what it is."""
    log = ms.evidence_log or []
    by_kind: dict[str, dict] = {}
    for e in log:
        b = by_kind.setdefault(e["kind"], {"count": 0, "avg_quality": 0.0, "weight": e["weight"]})
        b["count"] += 1
        b["avg_quality"] += e["credited"]
    for b in by_kind.values():
        b["avg_quality"] = round(b["avg_quality"] / b["count"], 3)
    return {
        "concept_slug": ms.concept_slug,
        "mastery": ms.mastery,
        "confidence": ms.confidence,
        "best_bloom": ms.best_bloom,
        "attempts": ms.attempts,
        "correct_attempts": ms.correct_attempts,
        "evidence_by_kind": by_kind,
        "misconception_tags": ms.misconception_tags or [],
        "rationale": _rationale(ms, by_kind),
    }


def _rationale(ms: MasteryState, by_kind: dict) -> str:
    if not by_kind:
        return "No evidence yet — mastery starts at zero until you attempt something."
    highest = max((KIND_BLOOM.get(k, 0) for k in by_kind), default=0)
    kinds = ", ".join(sorted(by_kind))
    lead = f"Mastery {ms.mastery:.0%} (confidence {ms.confidence:.0%})."
    if highest <= 1:
        return f"{lead} Evidence so far is recall-level ({kinds}); predict/diagnose tasks will raise it."
    if highest <= 3:
        return f"{lead} You've shown explanation/prediction ({kinds}); apply & defend tasks unlock full mastery."
    return f"{lead} You've demonstrated higher-order transfer ({kinds})."
