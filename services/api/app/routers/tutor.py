"""Tutor endpoints: ask (grounded), sessions/history, teach-back analysis."""
from __future__ import annotations

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_or_create_user
from ..mastery import engine as mastery_engine
from ..models import Concept, TutorMessage, TutorSession, User
from ..tutor.service import answer_question, detect_concepts
import json

router = APIRouter(prefix="/tutor", tags=["tutor"])


def map_engine(provider: str | None, engine: str | None = None) -> str | None:
    p = (provider or engine or "auto").lower()
    if p in ("demo", "offline"):
        return "offline"
    if p == "auto":
        return None
    if p in ("nim", "openai"):
        return p
    return engine


class AskRequest(BaseModel):
    question: str
    session_id: int | None = None
    mode: str = "course"          # course | research
    depth: str = "engineer"       # school | engineer | research
    engine: str | None = None     # offline | openai | nim
    provider: str | None = None   # auto | nim | openai | demo


class SessionCreate(BaseModel):
    mode: str = "course"
    depth: str = "engineer"
    title: str = "New session"


@router.post("/sessions")
def create_session(
    req: SessionCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_or_create_user),
) -> dict:
    session = TutorSession(user_id=user.id, mode=req.mode, depth=req.depth, title=req.title[:80])
    db.add(session)
    db.commit()
    db.refresh(session)
    return {"id": session.id, "title": session.title, "mode": session.mode, "depth": session.depth}


class MessageRequest(BaseModel):
    content: str
    mode: str = "course"
    depth: str = "engineer"
    provider: str = "auto"


@router.post("/sessions/{session_id}/messages")
def post_message(
    session_id: int,
    req: MessageRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_or_create_user),
):
    session = db.get(TutorSession, session_id)
    if not session or session.user_id != user.id:
        session = TutorSession(user_id=user.id, mode=req.mode, depth=req.depth,
                               title=req.content[:80])
        db.add(session)
        db.flush()

    db.add(TutorMessage(session_id=session.id, role="learner", content=req.content))
    result = answer_question(
        db, user_id=user.id, question=req.content, mode=req.mode, depth=req.depth,
        engine=map_engine(req.provider),
    )
    db.add(TutorMessage(
        session_id=session.id, role="tutor", content=result["answer"],
        intent=result["intent"], evidence_type=result["evidence_type"],
        citations=result["citations"], concepts=[c["slug"] for c in result["concepts"]],
        provider_trace_id=result["provider_trace_id"],
    ))
    db.commit()
    sid = session.id
    answer = result["answer"]

    def gen():
        chunk_size = 48
        for i in range(0, len(answer), chunk_size):
            yield f"data: {json.dumps({'delta': answer[i:i+chunk_size]})}\n\n"
        done = {
            "done": True,
            "session_id": sid,
            "answer": answer,
            "citations": result["citations"],
            "evidence_type": result["evidence_type"],
            "intent": result["intent"],
            "concepts": result["concepts"],
            "telemetry": {
                "provider_trace_id": result.get("provider_trace_id"),
                "how_served": (result.get("served_by") or {}).get("provider") or "offline",
            },
        }
        yield f"data: {json.dumps(done)}\n\n"

    return StreamingResponse(gen(), media_type="text/event-stream")


@router.post("/ask")
def ask(
    req: AskRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_or_create_user),
) -> dict:
    session = None
    if req.session_id:
        session = db.get(TutorSession, req.session_id)
    if not session or session.user_id != user.id:
        session = TutorSession(user_id=user.id, mode=req.mode, depth=req.depth,
                               title=req.question[:80])
        db.add(session)
        db.flush()

    db.add(TutorMessage(session_id=session.id, role="learner", content=req.question))

    result = answer_question(
        db, user_id=user.id, question=req.question, mode=req.mode, depth=req.depth,
        engine=map_engine(req.provider, req.engine),
    )

    db.add(TutorMessage(
        session_id=session.id, role="tutor", content=result["answer"],
        intent=result["intent"], evidence_type=result["evidence_type"],
        citations=result["citations"], concepts=[c["slug"] for c in result["concepts"]],
        provider_trace_id=result["provider_trace_id"],
    ))
    # Interacting with a concept is (weak) 'viewed' evidence.
    for c in result["concepts"]:
        mastery_engine.record_evidence(db, user.id, c["slug"], kind="viewed", quality=1.0,
                                       detail="tutor interaction")
    db.commit()

    result["session_id"] = session.id
    return result


@router.get("/sessions")
def list_sessions(db: Session = Depends(get_db), user: User = Depends(get_or_create_user)) -> dict:
    sessions = list(db.scalars(
        select(TutorSession).where(TutorSession.user_id == user.id)
        .order_by(TutorSession.created_at.desc())))
    return {"sessions": [{"id": s.id, "title": s.title, "mode": s.mode,
                          "created_at": s.created_at.isoformat()} for s in sessions]}


@router.get("/sessions/{session_id}")
def get_session(session_id: int, db: Session = Depends(get_db),
                user: User = Depends(get_or_create_user)) -> dict:
    session = db.get(TutorSession, session_id)
    if not session or session.user_id != user.id:
        return {"messages": []}
    return {
        "id": session.id, "title": session.title, "mode": session.mode,
        "messages": [
            {"role": m.role, "content": m.content, "evidence_type": m.evidence_type,
             "citations": m.citations, "concepts": m.concepts, "intent": m.intent}
            for m in session.messages
        ],
    }


class TeachBackRequest(BaseModel):
    concept_slug: str
    transcript: str


@router.post("/teach-back")
def teach_back(
    req: TeachBackRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_or_create_user),
) -> dict:
    """Analyze a learner's explanation against a concept's key ideas (spec §34)."""
    concept = db.scalar(select(Concept).where(Concept.slug == req.concept_slug))
    if not concept:
        return {"error": "concept not found"}

    from ..retrieval.embeddings import tokenize
    said = set(tokenize(req.transcript))

    # Required ideas: tokens from the engineer explanation + related concept names.
    key_terms = [t for t in tokenize(concept.explain_engineer) if len(t) > 4]
    important = sorted(set(key_terms), key=key_terms.index)[:10]
    correctly = [t for t in important if t in said]
    missing = [t for t in important if t not in said]

    # Confused concepts: mentions of the *other* side of a known misconception.
    detected = detect_concepts(db, req.transcript, limit=4)
    confused = [c.slug for c in detected if c.slug != concept.slug]

    quality = len(correctly) / len(important) if important else (1.0 if said else 0.0)
    ms = mastery_engine.record_evidence(
        db, user.id, req.concept_slug, kind="teach_back", quality=quality,
        detail="teach-back")
    db.commit()

    return {
        "concept": concept.name,
        "correctly_explained": correctly,
        "missing": missing,
        "possibly_confused_with": confused,
        "quality": round(quality, 3),
        "suggested_explanation": concept.explain_engineer,
        "mastery": {"mastery": ms.mastery, "confidence": ms.confidence},
        "evidence_type": "TUTOR_INTERPRETATION",
    }
