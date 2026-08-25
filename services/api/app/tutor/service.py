"""Tutor service: grounded, evidence-labeled, source-cited answers.

Pipeline (traced end-to-end):
  question -> intent -> concept detection -> retrieval (course spans) -> compose grounded draft
           -> provider (offline default / OpenAI / NIM) -> answer + citations + telemetry.

Course Mode uses only supplied sources + imported ACTUAL_RUN evidence. Research Mode may add
EXTERNAL_RESEARCH (clearly labeled) and never silently overwrites the course explanation.
"""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import Concept, ProviderTrace, SourceSpan
from ..providers.registry import get_tutor_provider
from ..research.perplexity import PerplexityResearchProvider
from ..retrieval.embeddings import cosine, get_embedding_provider, tokenize
from ..retrieval.search import hybrid_search
from .intents import detect_intent

DEPTH_FIELD = {
    "school": "explain_school",
    "engineer": "explain_engineer",
    "research": "explain_research",
}


def detect_concepts(db: Session, text: str, limit: int = 3) -> list[Concept]:
    concepts = list(db.scalars(select(Concept)))
    if not concepts:
        return []
    tokens = set(tokenize(text))
    scored: list[tuple[float, Concept]] = []
    provider = get_embedding_provider()
    q_vec = provider.embed(text)
    for c in concepts:
        alias_hit = 0.0
        for alias in [c.name, *(c.aliases or [])]:
            at = set(tokenize(alias))
            if at and at <= tokens:
                alias_hit = max(alias_hit, 1.0)
            elif at and (at & tokens):
                alias_hit = max(alias_hit, len(at & tokens) / len(at))
        sem = (cosine(q_vec, c.embedding) + 1) / 2 if c.embedding else 0.0
        score = 0.75 * alias_hit + 0.25 * sem
        # Concept detection is alias-driven. The offline hashing embedding is not semantically
        # meaningful enough to detect concepts on its own (it produces noise on off-topic text),
        # so we require a real alias/keyword overlap. Span retrieval handles fuzzy matching.
        if alias_hit >= 0.34:
            scored.append((score, c))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [c for _, c in scored[:limit]]


def _depth_text(concept: Concept, depth: str) -> str:
    field = DEPTH_FIELD.get(depth, "explain_engineer")
    return getattr(concept, field, "") or concept.short_definition


def compose_grounded_answer(
    intent: str,
    depth: str,
    concepts: list[Concept],
    hits: list,
    research_snippets: list[dict],
    question: str,
) -> tuple[str, list[dict], str]:
    """Compose a deterministic, source-grounded answer. Returns (text, citations, evidence_type)."""
    # Only treat sufficiently-relevant hits as course support. The retriever always returns a
    # top-k, and the offline embedding inflates semantic similarity on off-topic text, so we
    # require a real lexical signal (shared content words) — off-topic questions have ~none.
    strong_hits = [h for h in hits if h.lexical >= 0.12 and h.score >= 0.35]

    citations: list[dict] = []
    for h in strong_hits[:4]:
        citations.append({**h.span.provenance(), "score": round(h.score, 3)})

    if not concepts and not strong_hits and not research_snippets:
        return (
            "This is not established by the supplied course material. Try naming a specific "
            "concept (e.g. Carlini & Wagner, HopSkipJump, membership inference), or switch to "
            "Research Mode to allow external sources.",
            [], "COURSE_SOURCE",
        )
    hits = strong_hits

    parts: list[str] = []
    if concepts:
        c = concepts[0]
        if intent == "analogy" and c.analogy:
            parts.append(f"**Analogy — {c.name}:** {c.analogy}")
        parts.append(f"**{c.name}.** {_depth_text(c, depth)}")
        if intent == "compare" and len(concepts) >= 2:
            other = concepts[1]
            parts.append(
                f"**vs {other.name}:** {_depth_text(other, depth)}"
            )
        if c.common_misconceptions:
            parts.append("**Watch out:** " + "; ".join(c.common_misconceptions[:2]))

    if hits:
        top = hits[0].span
        snippet = top.text.strip().replace("\n", " ")
        if len(snippet) > 360:
            snippet = snippet[:360] + "…"
        prov = top.provenance()
        loc = prov.get("file", "")
        if "cell_index" in prov:
            loc += f" · cell {prov['cell_index']}"
        elif "page" in prov:
            loc += f" · page {prov['page']}"
        parts.append(f"**From the course** ({loc}): “{snippet}”")

    evidence = "TUTOR_INTERPRETATION"
    if research_snippets:
        rp = "; ".join(f"{s['title']}" for s in research_snippets[:2])
        parts.append(f"**External research (EXTERNAL_RESEARCH):** {rp}")
        for s in research_snippets[:3]:
            citations.append({"source_type": "external", "file": s.get("url", ""), "section": s.get("title", "")})
        evidence = "EXTERNAL_RESEARCH"

    if intent == "quiz":
        parts.append("_Want to try? Ask me to 'quiz me on this' and I'll pull a graded question._")

    return "\n\n".join(parts), citations, evidence


def build_system_prompt(mode: str, depth: str, context_block: str) -> str:
    grounding = (
        "You are a rigorous adversarial-ML tutor. Ground every claim ONLY in the CONTEXT below, "
        "which comes from the supplied NVIDIA course. If the context does not support an answer, "
        "say 'This is not established by the supplied course material.' Never invent notebook "
        "cells, metrics, or results. Distinguish what the course teaches from what a simulation "
        "predicts from what was actually measured."
    )
    if mode == "research":
        grounding += (
            " Research Mode: you may use the EXTERNAL RESEARCH section, but label it clearly and "
            "never let it overwrite the course's explanation."
        )
    return f"{grounding}\n\nExplanation depth: {depth}.\n\nCONTEXT:\n{context_block}"


def answer_question(
    db: Session,
    *,
    user_id: int | None,
    question: str,
    mode: str = "course",
    depth: str = "engineer",
    engine: str | None = None,
    course_id: int | None = None,
) -> dict:
    intent = detect_intent(question)
    if intent == "simpler":
        depth = "school"
    elif intent == "deeper":
        depth = "research"

    concepts = detect_concepts(db, question)
    hits = hybrid_search(db, question, course_id=course_id, limit=6)

    research_snippets: list[dict] = []
    if mode == "research":
        research = PerplexityResearchProvider()
        if research.available():
            research_snippets = research.search(question)

    composed, citations, evidence = compose_grounded_answer(
        intent, depth, concepts, hits, research_snippets, question
    )

    # Context block for LLM providers (offline provider uses the composed draft directly).
    context_lines = []
    for h in hits[:5]:
        prov = h.span.provenance()
        context_lines.append(f"[{prov.get('file')} cell {prov.get('cell_index', prov.get('page', '-'))}] "
                             f"{h.span.text[:500]}")
    for c in concepts:
        context_lines.append(f"[concept:{c.slug}] {c.short_definition}")
    for s in research_snippets:
        context_lines.append(f"[EXTERNAL {s.get('title')}] {s.get('snippet', '')[:400]}")
    context_block = "\n\n".join(context_lines) if context_lines else "(no supporting course context found)"

    system = build_system_prompt(mode, depth, context_block)
    provider, requested_ok = get_tutor_provider(engine)
    messages = [
        {"role": "user", "content": question},
        {"role": "system", "name": "composed_answer", "content": composed},
    ]
    reply = provider.complete(system, messages)

    trace = ProviderTrace(
        user_id=user_id,
        feature="tutor",
        provider=reply.provider,
        model=reply.model,
        input_tokens=reply.input_tokens,
        output_tokens=reply.output_tokens,
        latency_ms=reply.latency_ms,
        ttft_ms=reply.ttft_ms,
        tpot_ms=reply.tpot_ms,
        tokens_per_sec=reply.tokens_per_sec,
        trace_id=reply.trace_id,
        grounded=reply.grounded,
    )
    db.add(trace)
    db.flush()

    disclosure = None
    if engine and engine != "offline" and not requested_ok:
        disclosure = f"Requested engine '{engine}' is offline; answered with the source-grounded offline tutor."

    return {
        "answer": reply.text,
        "intent": intent,
        "mode": mode,
        "depth": depth,
        "evidence_type": evidence,
        "citations": citations,
        "concepts": [{"slug": c.slug, "name": c.name} for c in concepts],
        "provider_disclosure": disclosure,
        "served_by": {
            "provider": reply.provider,
            "model": reply.model,
            "input_tokens": reply.input_tokens,
            "output_tokens": reply.output_tokens,
            "latency_ms": reply.latency_ms,
            "ttft_ms": reply.ttft_ms,
            "tpot_ms": reply.tpot_ms,
            "tokens_per_sec": reply.tokens_per_sec,
            "trace_id": reply.trace_id,
        },
        "provider_trace_id": trace.id,
    }
