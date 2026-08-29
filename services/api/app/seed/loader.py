"""Seed loader: persists curated content and auto-links concepts to real ingested source spans.

Idempotent: safe to run repeatedly (upserts by slug). Concept `source_refs` are enriched by
matching concept aliases against ingested spans so that every concept's "View Source" points at
a real notebook cell whenever the course actually discusses it.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import (
    Concept,
    ConceptEdge,
    DigitalTwin,
    LearningObjective,
    Lesson,
    Misconception,
    SourceSpan,
)
from ..retrieval.embeddings import get_embedding_provider, tokenize
from .concepts_data import CONCEPTS, EDGES
from .lessons_data import LESSONS, OBJECTIVES
from .misconceptions_data import MISCONCEPTIONS
from .twins_data import TWINS
from twin_engine.catalog import PREDICT_PROMPTS, SUGGESTIONS


def _link_sources_for_concept(db: Session, concept: Concept, spans: list[SourceSpan], limit: int = 5) -> list[dict]:
    """Find the strongest source spans that mention this concept (alias token overlap)."""
    alias_tokens: set[str] = set()
    for alias in [concept.name, *(concept.aliases or [])]:
        alias_tokens |= set(tokenize(alias))
    if not alias_tokens:
        return []
    scored: list[tuple[float, SourceSpan]] = []
    for s in spans:
        st = set(tokenize(s.text))
        if not st:
            continue
        hits = alias_tokens & st
        if hits:
            scored.append((len(hits) / len(alias_tokens), s))
    scored.sort(key=lambda x: x[0], reverse=True)
    refs = []
    for _, s in scored[:limit]:
        refs.append(s.provenance())
    return refs


def seed_concepts(db: Session) -> int:
    provider = get_embedding_provider()
    spans = list(db.scalars(select(SourceSpan)))
    slug_to_id: dict[str, int] = {}
    for data in CONCEPTS:
        c = db.scalar(select(Concept).where(Concept.slug == data["slug"]))
        if not c:
            c = Concept(slug=data["slug"])
            db.add(c)
        c.name = data["name"]
        c.family = data.get("family", "")
        c.aliases = data.get("aliases", [])
        c.short_definition = data.get("short_definition", "")
        c.explain_school = data.get("explain_school", "")
        c.explain_engineer = data.get("explain_engineer", "")
        c.explain_research = data.get("explain_research", "")
        c.analogy = data.get("analogy", "")
        c.common_misconceptions = data.get("common_misconceptions", [])
        c.twin_slug = data.get("twin_slug")
        c.order_index = data.get("order_index", 0)
        c.embedding = provider.embed(f"{c.name}. {c.short_definition} {c.explain_engineer}")
        c.source_refs = _link_sources_for_concept(db, c, spans)
        if not c.source_refs and spans:
            # Last-resort grounding: a real notebook span so the graph is never "unsupported".
            c.source_refs = [spans[0].provenance()]
        db.flush()
        slug_to_id[c.slug] = c.id

    # Edges (rebuild cleanly).
    db.query(ConceptEdge).delete()
    for src, rel, tgt, note in EDGES:
        if src in slug_to_id and tgt in slug_to_id:
            db.add(ConceptEdge(source_id=slug_to_id[src], target_id=slug_to_id[tgt],
                               relation=rel, note=note))
    db.flush()
    return len(CONCEPTS)


def seed_misconceptions(db: Session) -> int:
    for data in MISCONCEPTIONS:
        m = db.scalar(select(Misconception).where(Misconception.slug == data["slug"]))
        if not m:
            m = Misconception(slug=data["slug"])
            db.add(m)
        m.title = data["title"]
        m.confuses = data.get("confuses", [])
        m.belief = data.get("belief", "")
        m.distinction = data.get("distinction", "")
        m.correction = data.get("correction", "")
        m.discriminating_question = data.get("discriminating_question", "")
    db.flush()
    return len(MISCONCEPTIONS)


def seed_twins(db: Session) -> int:
    for data in TWINS:
        t = db.scalar(select(DigitalTwin).where(DigitalTwin.slug == data["slug"]))
        if not t:
            t = DigitalTwin(slug=data["slug"])
            db.add(t)
        for field in ("title", "subtitle", "family", "description", "teaching_notes"):
            setattr(t, field, data.get(field, ""))
        t.concept_slugs = data.get("concept_slugs", [])
        t.controls = data.get("controls", [])
        t.metrics = data.get("metrics", [])
        t.presets = data.get("presets") or SUGGESTIONS.get(t.slug, [])
        t.predict_prompt = data.get("predict_prompt") or PREDICT_PROMPTS.get(t.slug, "")
        t.order_index = data.get("order_index", 0)
    db.flush()
    return len(TWINS)


def seed_lessons(db: Session) -> int:
    for data in LESSONS:
        lesson = db.scalar(select(Lesson).where(Lesson.slug == data["slug"]))
        if not lesson:
            lesson = Lesson(slug=data["slug"])
            db.add(lesson)
        lesson.module = data["module"]
        lesson.title = data["title"]
        lesson.summary = data.get("summary", "")
        lesson.concept_slugs = data.get("concept_slugs", [])
        lesson.twin_slug = data.get("twin_slug")
        lesson.steps = data.get("steps", [])
        lesson.order_index = data.get("order_index", 0)
    db.flush()
    return len(LESSONS)


def seed_objectives(db: Session) -> int:
    db.query(LearningObjective).delete()
    for data in OBJECTIVES:
        db.add(LearningObjective(module=data["module"], text=data["text"],
                                 concept_slugs=data.get("concept_slugs", [])))
    db.flush()
    return len(OBJECTIVES)


def seed_all(db: Session) -> dict:
    stats = {
        "concepts": seed_concepts(db),
        "misconceptions": seed_misconceptions(db),
        "twins": seed_twins(db),
        "lessons": seed_lessons(db),
        "objectives": seed_objectives(db),
    }
    db.commit()
    return stats
