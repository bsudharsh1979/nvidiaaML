"""Learner-state models: users, mastery, questions, attempts, reviews, predictions, notes."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    handle: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    display_name: Mapped[str] = mapped_column(String(128), default="Learner")
    depth_preference: Mapped[str] = mapped_column(String(16), default="engineer")
    onboarded: Mapped[bool] = mapped_column(Boolean, default=False)
    settings: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)
    last_active_context: Mapped[dict] = mapped_column(JSON, default=dict)


class MasteryState(Base):
    __tablename__ = "mastery_states"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    concept_slug: Mapped[str] = mapped_column(String(128), index=True)
    mastery: Mapped[float] = mapped_column(Float, default=0.0)      # 0..1 explainable estimate
    confidence: Mapped[float] = mapped_column(Float, default=0.0)   # 0..1 (evidence sufficiency)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    correct_attempts: Mapped[int] = mapped_column(Integer, default=0)
    hints_used: Mapped[int] = mapped_column(Integer, default=0)
    best_bloom: Mapped[int] = mapped_column(Integer, default=0)
    misconception_tags: Mapped[list] = mapped_column(JSON, default=list)
    evidence_log: Mapped[list] = mapped_column(JSON, default=list)  # explainable history
    last_reviewed: Mapped[datetime | None] = mapped_column(nullable=True)
    updated_at: Mapped[datetime] = mapped_column(default=_utcnow, onupdate=_utcnow)


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    external_id: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    module: Mapped[str] = mapped_column(String(128), index=True)
    qtype: Mapped[str] = mapped_column(String(32), index=True)
    bloom: Mapped[int] = mapped_column(Integer, default=1, index=True)
    difficulty: Mapped[float] = mapped_column(Float, default=0.5)
    prompt: Mapped[str] = mapped_column(Text)
    options: Mapped[list] = mapped_column(JSON, default=list)     # for mcq/multi-select
    answer: Mapped[dict] = mapped_column(JSON, default=dict)      # canonical answer + rubric keys
    explanation: Mapped[str] = mapped_column(Text, default="")
    concept_slugs: Mapped[list] = mapped_column(JSON, default=list)
    misconception_slugs: Mapped[list] = mapped_column(JSON, default=list)
    source_refs: Mapped[list] = mapped_column(JSON, default=list)
    evidence_type: Mapped[str] = mapped_column(String(32), default="COURSE_SOURCE")
    validated: Mapped[bool] = mapped_column(Boolean, default=True)
    dedupe_hash: Mapped[str] = mapped_column(String(64), default="", index=True)


class QuestionAttempt(Base):
    __tablename__ = "question_attempts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"), index=True)
    response: Mapped[dict] = mapped_column(JSON, default=dict)
    correct: Mapped[bool] = mapped_column(Boolean, default=False)
    score: Mapped[float] = mapped_column(Float, default=0.0)  # partial credit 0..1
    hints_used: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    detected_misconceptions: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)


class ReviewItem(Base):
    """FSRS spaced-repetition card generated from weak concepts / wrong answers."""

    __tablename__ = "review_items"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    concept_slug: Mapped[str] = mapped_column(String(128), index=True)
    question_id: Mapped[int | None] = mapped_column(
        ForeignKey("questions.id", ondelete="SET NULL"), nullable=True
    )
    reason: Mapped[str] = mapped_column(String(64), default="weak_concept")
    # FSRS state
    stability: Mapped[float] = mapped_column(Float, default=0.0)
    difficulty: Mapped[float] = mapped_column(Float, default=5.0)
    reps: Mapped[int] = mapped_column(Integer, default=0)
    lapses: Mapped[int] = mapped_column(Integer, default=0)
    last_review: Mapped[datetime | None] = mapped_column(nullable=True)
    due: Mapped[datetime] = mapped_column(default=_utcnow, index=True)
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)


class LearnerPrediction(Base):
    """Captured predictions before an experiment is revealed (active learning, spec §17)."""

    __tablename__ = "learner_predictions"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    context: Mapped[str] = mapped_column(String(128), default="")  # twin slug / lesson step
    prompt: Mapped[str] = mapped_column(Text, default="")
    predicted: Mapped[dict] = mapped_column(JSON, default=dict)
    observed: Mapped[dict] = mapped_column(JSON, default=dict)
    correct: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    reflection: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)


class Note(Base):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    target_type: Mapped[str] = mapped_column(String(32), default="concept")
    target_ref: Mapped[str] = mapped_column(String(256), default="")
    body: Mapped[str] = mapped_column(Text, default="")
    bookmarked: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(default=_utcnow)
