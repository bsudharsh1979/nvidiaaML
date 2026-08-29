"""Provider registry + status board (spec §64). Core app never silently switches providers."""
from __future__ import annotations

from ..config import settings
from .base import TutorModelProvider
from .nim import NvidiaNIMProvider
from .offline import OfflineDeterministicProvider
from .openai import OpenAIProvider

_TUTOR_PROVIDERS: dict[str, TutorModelProvider] = {
    "offline": OfflineDeterministicProvider(),
    "openai": OpenAIProvider(),
    "nim": NvidiaNIMProvider(),
}


def get_tutor_provider(engine: str | None = None) -> tuple[TutorModelProvider, bool]:
    """Return (provider, requested_available). Falls back to offline with disclosure."""
    requested = (engine or settings.tutor_engine or "offline").lower()
    provider = _TUTOR_PROVIDERS.get(requested, _TUTOR_PROVIDERS["offline"])
    if provider.available():
        return provider, True
    return _TUTOR_PROVIDERS["offline"], False


def provider_status() -> list[dict]:
    """The full status board across intelligence, voice, and research providers."""
    def _row(name, connected, configured, note=""):
        state = "Connected" if connected else ("Not configured" if not configured else "Offline")
        return {"provider": name, "state": state, "connected": connected, "configured": configured, "note": note}

    return [
        _row("OpenAI", bool(settings.openai_api_key), bool(settings.openai_api_key),
             "Tutor + embeddings when configured."),
        _row("NVIDIA NIM", bool(settings.nim_base_url), bool(settings.nim_base_url),
             "OpenAI-compatible tutor engine."),
        _row("Offline tutor", True, True, "Always available, source-grounded default."),
        _row("ElevenLabs", bool(settings.elevenlabs_api_key), bool(settings.elevenlabs_api_key),
             "Premium TTS / voice."),
        _row("Sarvam", bool(settings.sarvam_api_key), bool(settings.sarvam_api_key),
             "Indic languages & translation."),
        _row("Perplexity", bool(settings.perplexity_api_key), bool(settings.perplexity_api_key),
             "Research Mode external retrieval."),
        _row("Langfuse", bool(settings.langfuse_public_key), bool(settings.langfuse_public_key),
             "Tutor tracing / cost."),
    ]
