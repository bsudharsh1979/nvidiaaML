"""Health, provider status board, and settings summary."""
from __future__ import annotations

from fastapi import APIRouter

from ..config import settings
from ..providers.registry import provider_status
from ..voice.providers import voice_status

router = APIRouter(tags=["system"])


@router.get("/health")
def health() -> dict:
    return {"status": "ok", "app": settings.app_name, "environment": settings.environment}


@router.get("/providers")
def providers() -> dict:
    """The graceful provider status board (spec §64). Core app works even if all optional fail."""
    return {
        "intelligence_and_research": provider_status(),
        "voice": voice_status(),
        "tutor_engine": settings.tutor_engine,
        "embedding_provider": settings.embedding_provider,
        "database": "sqlite" if settings.is_sqlite else "postgres",
    }


@router.get("/settings/summary")
def settings_summary() -> dict:
    return {
        "app_name": settings.app_name,
        "course_materials_dir": settings.course_materials_dir,
        "database": "sqlite" if settings.is_sqlite else "postgres",
        "tutor_engine": settings.tutor_engine,
        "monthly_token_budget": settings.monthly_token_budget,
    }
