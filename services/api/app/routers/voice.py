"""Voice endpoints (optional). Status is always available; synthesis is guarded by keys."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel

from ..voice.providers import get_voice_provider, voice_status

router = APIRouter(prefix="/voice", tags=["voice"])


@router.get("/status")
def status() -> dict:
    providers = voice_status()
    return {"providers": providers,
            "any_available": any(p["connected"] for p in providers),
            "fallback": "Browser SpeechSynthesis + text is used when no provider is configured."}


class TTSRequest(BaseModel):
    text: str
    provider: str | None = None
    voice_id: str | None = None


@router.post("/tts")
def tts(req: TTSRequest) -> Response:
    provider = get_voice_provider(req.provider)
    if not provider.available():
        raise HTTPException(
            503,
            f"Voice provider '{provider.name}' is not configured. Add the API key, or use the "
            "browser speech fallback in the client.",
        )
    try:
        audio = provider.synthesize(req.text, voice_id=req.voice_id)
    except Exception as exc:
        raise HTTPException(502, f"voice synthesis failed: {exc}")
    return Response(content=audio, media_type="audio/mpeg")
