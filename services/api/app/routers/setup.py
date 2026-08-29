"""Go-live checklist: which keys/providers are configured."""

from __future__ import annotations

from fastapi import APIRouter

from ..config import settings
from ..providers.registry import provider_status
from ..voice.providers import voice_status

router = APIRouter(prefix="/setup", tags=["setup"])


@router.get("")
def setup() -> dict:
    intel = provider_status()
    voice = voice_status()
    checks = [
        {"id": "offline-core", "label": "Zero-key core (offline tutor + SQLite)",
         "ok": True, "detail": "Always on. No keys required."},
        {"id": "openai", "label": "OpenAI tutor",
         "ok": bool(settings.openai_api_key),
         "detail": "OPENAI_API_KEY" if settings.openai_api_key else "not set"},
        {"id": "nim", "label": "NVIDIA NIM tutor",
         "ok": bool(settings.nvidia_api_key or settings.nim_base_url),
         "detail": "NVIDIA_API_KEY / NIM_BASE_URL"},
        {"id": "elevenlabs", "label": "ElevenLabs TTS (narration)",
         "ok": bool(settings.elevenlabs_api_key),
         "detail": "ELEVENLABS_API_KEY — walkthroughs fall back to browser speech"},
        {"id": "sarvam", "label": "Sarvam TTS (Indic)",
         "ok": bool(settings.sarvam_api_key), "detail": "SARVAM_API_KEY"},
        {"id": "perplexity", "label": "Perplexity research mode",
         "ok": bool(settings.perplexity_api_key), "detail": "PERPLEXITY_API_KEY"},
        {"id": "postgres", "label": "Postgres (optional)",
         "ok": not settings.is_sqlite,
         "detail": "sqlite" if settings.is_sqlite else "postgres"},
    ]
    return {
        "ready": True,
        "zero_key_demo": True,
        "checks": checks,
        "intelligence": intel,
        "voice": voice,
        "next": "Open /notebooks?walkthrough=1 on the flagship evasion notebook, then run the evasion twin.",
    }
