"""Learning-loop aliases (diagnostics, practice, FSRS, mastery)."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ..db import get_db
from ..deps import get_or_create_user
from ..models import User
from . import diagnostic, progress, questions, review

router = APIRouter(prefix="/learning", tags=["learning"])


@router.get("/reviews/due")
def reviews_due(db: Session = Depends(get_db), user: User = Depends(get_or_create_user)):
    return review.due(db=db, user=user)


@router.get("/mastery")
def mastery(db: Session = Depends(get_db), user: User = Depends(get_or_create_user)):
    return progress.home(db=db, user=user)


@router.get("/diagnostic")
def diag(db: Session = Depends(get_db)):
    return diagnostic.get_diagnostic(db=db)


@router.get("/practice")
def practice(module: str | None = None, concept: str | None = None, limit: int = 8,
             db: Session = Depends(get_db), user: User = Depends(get_or_create_user)):
    return questions.practice_set(module=module, concept=concept, limit=limit, db=db, user=user)


@router.get("/misconceptions")
def misconceptions(db: Session = Depends(get_db)):
    from .concepts import all_misconceptions
    return all_misconceptions(db=db)
