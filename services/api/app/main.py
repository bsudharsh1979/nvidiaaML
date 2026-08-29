"""Adversarial Twin Academy — API entrypoint.

On startup it ensures tables exist and (in the offline demo) auto-bootstraps the content:
ingest course materials -> seed concepts/twins/lessons -> load the grounded Q&A bank. This makes
`uvicorn app.main:app` a one-command, zero-config launch with deterministic demo data.
"""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, select

from .config import settings
from .db import SessionLocal, init_db
from .models import Concept, SourceArtifact, User
from .routers import (
    admin,
    assessment,
    concepts,
    diagnostic,
    experiments,
    health,
    learning,
    lessons,
    notebooks,
    progress,
    questions,
    review,
    risks,
    search,
    setup,
    sources,
    tutor,
    twins,
    voice,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("academy")

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="A digital-twin technical learning platform for adversarial ML & AI security.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_origin_regex=settings.cors_origin_regex,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in (health.router, sources.router, notebooks.router, concepts.router, twins.router,
          tutor.router, questions.router, review.router, diagnostic.router, progress.router,
          experiments.router, lessons.router, voice.router, assessment.router, admin.router,
          risks.router, setup.router, learning.router, search.router):
    app.include_router(r, prefix="/api")


@app.on_event("startup")
def _startup() -> None:
    init_db()
    with SessionLocal() as db:
        has_sources = (db.scalar(select(func.count(SourceArtifact.id))) or 0) > 0
        has_concepts = (db.scalar(select(func.count(Concept.id))) or 0) > 0
    if not has_sources or not has_concepts:
        logger.info("Empty database detected — bootstrapping content (ingest + seed + questions)...")
        try:
            from .ingestion.pipeline import ingest_all
            from .questions.loader import load_questions
            from .seed.loader import seed_all

            with SessionLocal() as db:
                logger.info("Ingest: %s", ingest_all(db))
                logger.info("Seed: %s", seed_all(db))
                logger.info("Questions: %s", load_questions(db))
                from .models import User
                if not db.scalar(select(User).where(User.handle == "demo")):
                    db.add(User(handle="demo", display_name="Learner"))
                    db.commit()
        except Exception:
            logger.exception("Bootstrap failed; API is up but content may be empty.")


@app.get("/")
def root() -> dict:
    return {
        "name": settings.app_name,
        "docs": "/docs",
        "api": "/api",
        "course": "NVIDIA — Exploring Adversarial Machine Learning",
    }
