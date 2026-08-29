"""Risks tab API."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..seed.risks_data import RISKS

router = APIRouter(prefix="/risks", tags=["risks"])


@router.get("")
def list_risks() -> dict:
    return {"risks": RISKS, "total": len(RISKS)}


@router.get("/{risk_id}")
def get_risk(risk_id: str) -> dict:
    for r in RISKS:
        if r["id"] == risk_id:
            return r
    raise HTTPException(404, "risk not found")
