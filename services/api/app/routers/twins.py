"""Digital-twin endpoints: catalog, simulate (SIMULATED_RESULT), sweep for charts, predictions,
and an SSE stream for external renderers (e.g. an Omniverse bridge)."""
from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_or_create_user
from ..models import DigitalTwin, LearnerPrediction, TwinRun, User
from ..twins.engine import simulate, sweep
from twin_engine.catalog import PREDICT_PROMPTS, suggested_scenarios

router = APIRouter(prefix="/twins", tags=["twins"])


class SimulateRequest(BaseModel):
    inputs: dict = {}
    save: bool = False


class SweepRequest(BaseModel):
    control: str
    values: list[float]
    base_inputs: dict = {}


class PredictionRequest(BaseModel):
    twin_slug: str
    prompt: str
    predicted: dict
    context: str = ""


@router.get("")
def list_twins(db: Session = Depends(get_db)) -> dict:
    twins = list(db.scalars(select(DigitalTwin).order_by(DigitalTwin.order_index)))
    return {"twins": [
        {"slug": t.slug, "title": t.title, "subtitle": t.subtitle, "family": t.family,
         "description": t.description, "concept_slugs": t.concept_slugs} for t in twins]}


@router.get("/{slug}")
def get_twin(slug: str, db: Session = Depends(get_db)) -> dict:
    t = db.scalar(select(DigitalTwin).where(DigitalTwin.slug == slug))
    if not t:
        raise HTTPException(404, "twin not found")
    return {
        "slug": t.slug, "title": t.title, "subtitle": t.subtitle, "family": t.family,
        "description": t.description, "controls": t.controls, "metrics": t.metrics,
        "presets": t.presets or suggested_scenarios(t.slug),
        "suggestions": suggested_scenarios(t.slug),
        "teaching_notes": t.teaching_notes,
        "predict_prompt": t.predict_prompt or PREDICT_PROMPTS.get(t.slug, ""),
        "concept_slugs": t.concept_slugs, "source_refs": t.source_refs,
    }


@router.post("/{slug}/simulate")
def run_simulation(
    slug: str,
    req: SimulateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_or_create_user),
) -> dict:
    try:
        result = simulate(slug, req.inputs)
    except KeyError:
        raise HTTPException(404, "twin not found")
    if req.save:
        db.add(TwinRun(user_id=user.id, twin_slug=slug, inputs=result.inputs,
                       outputs=result.outputs, evidence_type=result.evidence_type))
        db.commit()
    payload = {
        "twin_slug": slug, "inputs": result.inputs, "outputs": result.outputs,
        "evidence_type": result.evidence_type, "notes": result.notes,
        "warnings": result.warnings, "teaching_points": result.teaching_points,
        "series": result.series,
    }
    # Incident ground truth stays off the wire until the learner commits (engine withholds it).
    return payload


@router.post("/{slug}/run")
def run_twin(
    slug: str,
    req: SimulateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_or_create_user),
) -> dict:
    """Spec alias of simulate — same predict-gate on the client."""
    return run_simulation(slug, req, db, user)


@router.post("/{slug}/sweep")
def run_sweep(slug: str, req: SweepRequest) -> dict:
    try:
        return sweep(slug, req.control, req.values, req.base_inputs)
    except KeyError:
        raise HTTPException(404, "twin not found")


@router.post("/predict")
def record_prediction(
    req: PredictionRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_or_create_user),
) -> dict:
    """Capture a learner prediction BEFORE revealing the experiment (active learning)."""
    pred = LearnerPrediction(user_id=user.id, context=req.context or req.twin_slug,
                             prompt=req.prompt, predicted=req.predicted)
    db.add(pred)
    db.commit()
    db.refresh(pred)
    return {"prediction_id": pred.id, "status": "recorded"}


class ReflectRequest(BaseModel):
    observed: dict
    reflection: str = ""
    correct: bool | None = None


@router.post("/predict/{prediction_id}/reflect")
def reflect_prediction(
    prediction_id: int,
    req: ReflectRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_or_create_user),
) -> dict:
    pred = db.get(LearnerPrediction, prediction_id)
    if not pred or pred.user_id != user.id:
        raise HTTPException(404, "prediction not found")
    pred.observed = req.observed
    pred.reflection = req.reflection
    pred.correct = req.correct
    db.commit()
    return {"status": "updated", "prediction_id": prediction_id}


@router.get("/{slug}/stream")
async def stream_twin(slug: str) -> StreamingResponse:
    """SSE heartbeat + last-state channel for an external renderer/Omniverse bridge (spec §21)."""
    async def gen():
        yield f"event: hello\ndata: {json.dumps({'twin': slug})}\n\n"
        for _ in range(3):
            await asyncio.sleep(1)
            yield f"event: heartbeat\ndata: {json.dumps({'twin': slug, 'status': 'ready'})}\n\n"
    return StreamingResponse(gen(), media_type="text/event-stream")
