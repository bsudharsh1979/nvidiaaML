"""Experiment import + comparison workbench + explainer."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_or_create_user
from ..experiments.compare import compare, explain_experiment
from ..experiments.importer import build_experiment_records
from ..models import Experiment, User

router = APIRouter(prefix="/experiments", tags=["experiments"])


class ImportRequest(BaseModel):
    name: str
    content: str
    source_format: str = "json"  # json | csv
    kind: str = "attack_run"
    notes: str = ""


@router.post("/import")
def import_experiment(
    req: ImportRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_or_create_user),
) -> dict:
    try:
        records = build_experiment_records(req.name, req.content, req.source_format)
    except Exception as exc:
        raise HTTPException(400, f"could not parse import: {exc}")
    if not records:
        raise HTTPException(400, "no records parsed from the import")
    created = []
    for rec in records:
        exp = Experiment(
            user_id=user.id, name=rec["name"], kind=req.kind,
            source_format=rec["source_format"], metrics=rec["metrics"],
            metadata_=rec["metadata"], raw=rec["raw"], evidence_type="ACTUAL_RUN",
            notes=req.notes,
        )
        db.add(exp)
        db.flush()
        created.append({"id": exp.id, "name": exp.name, "metrics": exp.metrics})
    db.commit()
    return {"imported": len(created), "experiments": created, "evidence_type": "ACTUAL_RUN"}


@router.get("")
def list_experiments(db: Session = Depends(get_db), user: User = Depends(get_or_create_user)) -> dict:
    exps = list(db.scalars(select(Experiment).where(Experiment.user_id == user.id)
                           .order_by(Experiment.created_at.desc())))
    return {"experiments": [
        {"id": e.id, "name": e.name, "kind": e.kind, "metrics": e.metrics,
         "metadata": e.metadata_, "evidence_type": e.evidence_type,
         "created_at": e.created_at.isoformat()} for e in exps]}


@router.get("/{exp_id}/explain")
def explain(exp_id: int, db: Session = Depends(get_db),
            user: User = Depends(get_or_create_user)) -> dict:
    exp = db.get(Experiment, exp_id)
    if not exp or exp.user_id != user.id:
        raise HTTPException(404, "experiment not found")
    return explain_experiment(exp)


class CompareRequest(BaseModel):
    a_id: int
    b_id: int


@router.post("/compare")
def compare_experiments(
    req: CompareRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_or_create_user),
) -> dict:
    a = db.get(Experiment, req.a_id)
    b = db.get(Experiment, req.b_id)
    if not a or not b or a.user_id != user.id or b.user_id != user.id:
        raise HTTPException(404, "experiment not found")
    return compare(a, b)
