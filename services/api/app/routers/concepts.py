"""Concept graph: list, detail (3 depths + provenance), interactive map, misconceptions."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_or_create_user
from ..models import Concept, ConceptEdge, MasteryState, Misconception, User

router = APIRouter(prefix="/concepts", tags=["concepts"])


@router.get("")
def list_concepts(db: Session = Depends(get_db)) -> dict:
    concepts = list(db.scalars(select(Concept).order_by(Concept.order_index)))
    families: dict[str, list] = {}
    for c in concepts:
        families.setdefault(c.family or "General", []).append({
            "slug": c.slug, "name": c.name, "short_definition": c.short_definition,
            "twin_slug": c.twin_slug, "has_source": bool(c.source_refs),
        })
    return {"families": families, "total": len(concepts)}


@router.get("/graph")
def concept_graph(db: Session = Depends(get_db)) -> dict:
    concepts = list(db.scalars(select(Concept)))
    edges = list(db.scalars(select(ConceptEdge)))
    id_to_slug = {c.id: c.slug for c in concepts}
    return {
        "nodes": [{"id": c.slug, "label": c.name, "family": c.family,
                   "twin_slug": c.twin_slug} for c in concepts],
        "edges": [{"source": id_to_slug.get(e.source_id), "target": id_to_slug.get(e.target_id),
                   "relation": e.relation, "note": e.note} for e in edges
                  if e.source_id in id_to_slug and e.target_id in id_to_slug],
    }


@router.get("/{slug}")
def get_concept(
    slug: str,
    db: Session = Depends(get_db),
    user: User = Depends(get_or_create_user),
) -> dict:
    c = db.scalar(select(Concept).where(Concept.slug == slug))
    if not c:
        raise HTTPException(404, "concept not found")
    edges = list(db.scalars(select(ConceptEdge)))
    concepts = {x.id: x for x in db.scalars(select(Concept))}
    related = []
    for e in edges:
        if e.source_id == c.id and e.target_id in concepts:
            related.append({"relation": e.relation, "concept": concepts[e.target_id].slug,
                            "name": concepts[e.target_id].name, "direction": "out", "note": e.note})
        elif e.target_id == c.id and e.source_id in concepts:
            related.append({"relation": e.relation, "concept": concepts[e.source_id].slug,
                            "name": concepts[e.source_id].name, "direction": "in", "note": e.note})
    prereqs = [r for r in related if r["relation"] == "PREREQUISITE_OF" and r["direction"] == "in"]

    ms = db.scalar(select(MasteryState).where(
        MasteryState.user_id == user.id, MasteryState.concept_slug == slug))

    mc = list(db.scalars(select(Misconception)))
    concept_mc = [m for m in mc if slug in (m.confuses or [])]

    return {
        "slug": c.slug, "name": c.name, "family": c.family, "aliases": c.aliases,
        "short_definition": c.short_definition,
        "explanations": {"school": c.explain_school, "engineer": c.explain_engineer,
                         "research": c.explain_research},
        "analogy": c.analogy,
        "common_misconceptions": c.common_misconceptions,
        "misconceptions": [{"slug": m.slug, "title": m.title, "distinction": m.distinction,
                            "discriminating_question": m.discriminating_question} for m in concept_mc],
        "source_refs": c.source_refs,
        "twin_slug": c.twin_slug,
        "related": related,
        "prerequisites": prereqs,
        "mastery": {"mastery": ms.mastery, "confidence": ms.confidence,
                    "best_bloom": ms.best_bloom} if ms else {"mastery": 0.0, "confidence": 0.0,
                                                             "best_bloom": 0},
    }


@router.get("/misconceptions/all")
def all_misconceptions(db: Session = Depends(get_db)) -> dict:
    mc = list(db.scalars(select(Misconception)))
    return {"misconceptions": [
        {"slug": m.slug, "title": m.title, "confuses": m.confuses, "belief": m.belief,
         "distinction": m.distinction, "correction": m.correction,
         "discriminating_question": m.discriminating_question} for m in mc]}
