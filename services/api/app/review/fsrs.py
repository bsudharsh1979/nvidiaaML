"""A compact FSRS-style spaced-repetition scheduler (spec §15).

Implements the core FSRS update: stability & difficulty evolve with each graded review, and the
next due date is the interval at which recall probability decays to a target retention. This is
a faithful, self-contained implementation (not the full 17-parameter optimizer) suitable for
generating "Reviews Due Today" cards from weak concepts, wrong answers, and misconceptions.
"""
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import ReviewItem

TARGET_RETENTION = 0.9
# Compact FSRS-like weights (initial stabilities for grades again/hard/good/easy, etc.).
W = [0.4, 0.9, 2.3, 10.9, 4.93, 0.94, 0.86, 0.01, 1.49, 0.14, 0.94, 2.18, 0.05, 0.34, 1.26, 0.29, 2.61]

# Grades: 1 again, 2 hard, 3 good, 4 easy.


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _aware(dt: datetime | None) -> datetime | None:
    """Coerce a possibly-naive datetime (e.g. reloaded from SQLite) to UTC-aware."""
    if dt is None:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _init_difficulty(grade: int) -> float:
    d = W[4] - (grade - 3) * W[5]
    return min(max(d, 1.0), 10.0)


def _init_stability(grade: int) -> float:
    return max(0.1, W[grade - 1])


def _interval_from_stability(stability: float) -> float:
    # Days until retrievability drops to TARGET_RETENTION. R(t) = (1 + t/(9S))^-1
    return max(1.0, 9 * stability * (1 / TARGET_RETENTION - 1))


def _next_stability(stability: float, difficulty: float, grade: int, retrievability: float) -> float:
    if grade == 1:  # lapse -> shrink stability
        s = (
            W[11]
            * pow(difficulty, -W[12])
            * (pow(stability + 1, W[13]) - 1)
            * math.exp(W[14] * (1 - retrievability))
        )
        return max(0.1, min(s, stability))
    hardness = W[15] if grade == 2 else 1.0
    easy = W[16] if grade == 4 else 1.0
    inc = (
        math.exp(W[8])
        * (11 - difficulty)
        * pow(stability, -W[9])
        * (math.exp(W[10] * (1 - retrievability)) - 1)
        * hardness
        * easy
    )
    return max(0.1, stability * (1 + inc))


def _retrievability(days_elapsed: float, stability: float) -> float:
    if stability <= 0:
        return 0.0
    return pow(1 + days_elapsed / (9 * stability), -1)


def review(item: ReviewItem, grade: int, now: datetime | None = None) -> ReviewItem:
    now = now or _utcnow()
    grade = max(1, min(4, grade))
    if item.reps == 0 or item.stability <= 0:
        item.stability = _init_stability(grade)
        item.difficulty = _init_difficulty(grade)
    else:
        elapsed = (now - (_aware(item.last_review) or now)).total_seconds() / 86400.0
        r = _retrievability(elapsed, item.stability)
        item.difficulty = min(max(item.difficulty - W[6] * (grade - 3), 1.0), 10.0)
        item.stability = _next_stability(item.stability, item.difficulty, grade, r)
    if grade == 1:
        item.lapses += 1
    item.reps += 1
    item.last_review = now
    interval_days = _interval_from_stability(item.stability)
    item.due = now + timedelta(days=interval_days)
    return item


def due_items(db: Session, user_id: int, now: datetime | None = None, limit: int = 50) -> list[ReviewItem]:
    now = now or _utcnow()
    stmt = (
        select(ReviewItem)
        .where(ReviewItem.user_id == user_id, ReviewItem.due <= now)
        .order_by(ReviewItem.due)
        .limit(limit)
    )
    return list(db.scalars(stmt))


def ensure_card(db: Session, user_id: int, concept_slug: str, reason: str, question_id: int | None = None) -> ReviewItem:
    existing = db.scalar(
        select(ReviewItem).where(
            ReviewItem.user_id == user_id, ReviewItem.concept_slug == concept_slug
        )
    )
    if existing:
        return existing
    item = ReviewItem(user_id=user_id, concept_slug=concept_slug, reason=reason, question_id=question_id)
    db.add(item)
    db.flush()
    return item
