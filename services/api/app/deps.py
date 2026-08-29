"""Shared FastAPI dependencies."""
from __future__ import annotations

from fastapi import Depends, Header
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import get_db
from .models import User


def get_or_create_user(
    db: Session = Depends(get_db),
    x_learner: str = Header(default="demo"),
) -> User:
    """Identify the learner by the X-Learner header (defaults to the offline demo learner).

    Keeps the demo zero-friction (no auth) while supporting multiple named learners.
    """
    handle = (x_learner or "demo").strip().lower()[:128]
    user = db.scalar(select(User).where(User.handle == handle))
    if not user:
        user = User(handle=handle, display_name="Learner" if handle == "demo" else handle.title())
        db.add(user)
        db.commit()
        db.refresh(user)
    return user
