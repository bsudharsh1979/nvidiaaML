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

    def synthesize(self, text: str, *, voice_id: str | None = None) -> bytes:
        if not self.available():
            raise RuntimeError("ElevenLabs not configured")
        vid = voice_id or settings.elevenlabs_voice_id or "Rachel"
        resp = httpx.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{vid}",
            headers={"xi-api-key": settings.elevenlabs_api_key, "accept": "audio/mpeg"},
            json={"text": text[:2500], "model_id": "eleven_turbo_v2"},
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

    def synthesize(self, text: str, *, voice_id: str | None = None, language: str = "en-IN") -> bytes:
        if not self.available():
            raise RuntimeError("Sarvam not configured")
        resp = httpx.post(
            "https://api.sarvam.ai/text-to-speech",
            headers={"api-subscription-key": settings.sarvam_api_key},
            json={"inputs": [text[:2500]], "target_language_code": language},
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
    }
    if name and name in providers:
        return providers[name]
    for p in providers.values():
        if p.available():
            return p
    return ElevenLabsVoiceProvider()
