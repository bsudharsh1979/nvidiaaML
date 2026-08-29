"""Voice provider abstraction (spec §37-39).

Voice is always OPTIONAL. Providers report a clear status and never block app startup. The web
client handles capture / interruption / barge-in; these adapters expose TTS + config and, where
available, streaming synthesis. Concrete network calls are wired behind keys; without keys the
providers report 'not configured' and the UI falls back to text + browser SpeechSynthesis.
"""
from __future__ import annotations

from abc import ABC, abstractmethod

import httpx

from ..config import settings
from .tts_text import elevenlabs_voice_settings, prepare_tts_text


class VoiceProvider(ABC):
    name = "base"
    capabilities: list[str] = []

    @abstractmethod
    def available(self) -> bool: ...

    def status(self) -> dict:
        return {"provider": self.name, "connected": self.available(), "capabilities": self.capabilities}

    def synthesize(self, text: str, *, voice_id: str | None = None) -> bytes:
        raise NotImplementedError


class ElevenLabsVoiceProvider(VoiceProvider):
    name = "elevenlabs"
    capabilities = ["tts", "streaming", "barge_in", "transcript"]

    def available(self) -> bool:
        return bool(settings.elevenlabs_api_key)

    def synthesize(self, text: str, *, voice_id: str | None = None, clip: bool = True,
                   language: str | None = None) -> bytes:
        if not self.available():
            raise RuntimeError("ElevenLabs not configured")
        vid = voice_id or settings.elevenlabs_voice_id or "Rachel"
        payload = {
            "text": prepare_tts_text(text, clip),
            "model_id": "eleven_turbo_v2",
            "voice_settings": elevenlabs_voice_settings(),
        }
        resp = httpx.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{vid}",
            headers={"xi-api-key": settings.elevenlabs_api_key, "accept": "audio/mpeg"},
            json=payload,
            timeout=60,
        )
        resp.raise_for_status()
        return resp.content


class SarvamVoiceProvider(VoiceProvider):
    """Indic languages, translation, transliteration (spec §38). Never mandatory."""

    name = "sarvam"
    capabilities = ["tts", "translation", "transliteration", "indic"]

    def available(self) -> bool:
        return bool(settings.sarvam_api_key)

    def synthesize(self, text: str, *, voice_id: str | None = None, language: str = "en-IN",
                   clip: bool = True) -> bytes:
        if not self.available():
            raise RuntimeError("Sarvam not configured")
        resp = httpx.post(
            "https://api.sarvam.ai/text-to-speech",
            headers={"api-subscription-key": settings.sarvam_api_key},
            json={"inputs": [prepare_tts_text(text, clip)], "target_language_code": language},
            timeout=60,
        )
        resp.raise_for_status()
        return resp.content


class OpenAIRealtimeVoiceProvider(VoiceProvider):
    """Optional realtime adapter (spec §39). Interface only unless a key is present."""

    name = "openai_realtime"
    capabilities = ["tts", "stt", "realtime", "barge_in"]

    def available(self) -> bool:
        return bool(settings.openai_api_key)


def voice_status() -> list[dict]:
    return [p.status() for p in (
        ElevenLabsVoiceProvider(), SarvamVoiceProvider(), OpenAIRealtimeVoiceProvider()
    )]


def get_voice_provider(name: str | None = None) -> VoiceProvider:
    providers = {
        "elevenlabs": ElevenLabsVoiceProvider(),
        "sarvam": SarvamVoiceProvider(),
        "openai_realtime": OpenAIRealtimeVoiceProvider(),
        "auto": None,
    }
    requested = (name or "auto").lower()
    if requested in ("elevenlabs", "sarvam", "openai_realtime"):
        return providers[requested]
    for p in (ElevenLabsVoiceProvider(), SarvamVoiceProvider(), OpenAIRealtimeVoiceProvider()):
        if p.available():
            return p
    return ElevenLabsVoiceProvider()
