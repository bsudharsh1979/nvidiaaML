"""Resolve artifacts/spans/notebooks by sha1 id or filename (cold-start-safe)."""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from .ids import STALE_NOTEBOOK, STALE_SOURCE, STALE_SPAN, looks_like_sha1
from .models import SourceArtifact, SourceSpan


def resolve_artifact(db: Session, id_or_name: str, *, notebook_only: bool = False) -> SourceArtifact:
    key = (id_or_name or "").strip()
    if not key:
        raise HTTPException(404, STALE_SOURCE)
    art = db.get(SourceArtifact, key)
    if art is None:
        # Filename fallback (and stem).
        stmt = select(SourceArtifact).where(SourceArtifact.filename == key)
        art = db.scalar(stmt)
    if art is None and "/" in key:
        art = db.scalar(select(SourceArtifact).where(SourceArtifact.relative_path == key))
    if art is None:
        # Case-insensitive filename.
        arts = list(db.scalars(select(SourceArtifact)))
        lower = key.lower()
        matches = [a for a in arts if a.filename.lower() == lower or a.filename.lower().endswith(lower)]
        art = matches[0] if len(matches) == 1 else None
    if art is None:
        msg = STALE_NOTEBOOK if notebook_only else STALE_SOURCE
        raise HTTPException(404, msg)
    if notebook_only and art.source_type != "notebook":
        raise HTTPException(404, STALE_NOTEBOOK)
    return art


def resolve_span(db: Session, span_id: str) -> SourceSpan:
    span = db.get(SourceSpan, span_id)
    if span is None:
        raise HTTPException(404, STALE_SPAN)
    return span


def is_legacy_numeric_id(value: str) -> bool:
    return value.isdigit() and not looks_like_sha1(value)
