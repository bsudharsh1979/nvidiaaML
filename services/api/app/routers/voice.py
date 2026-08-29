"""Voice endpoints (optional). Status is always available; synthesis is guarded by keys."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field

from ..voice.providers import get_voice_provider, voice_status
from ..voice.tts_text import prepare_tts_text

router = APIRouter(prefix="/voice", tags=["voice"])


@router.get("/status")
def status() -> dict:
    providers = voice_status()
    return {"providers": providers,
            "any_available": any(p["connected"] for p in providers),
            "fallback": "Browser SpeechSynthesis + text is used when no provider is configured."}


class TTSRequest(BaseModel):
    text: str
    provider: str = "auto"  # auto | elevenlabs | sarvam
    language: str | None = None
    clip: bool = Field(default=True, description="clip=false must NEVER shorten text")
    voice_id: str | None = None


@router.post("/tts")
def tts(req: TTSRequest) -> Response:
    # Walkthroughs MUST send clip=false. This assignment is the regression lock:
    # prepare_tts_text is a no-op when clip is false, even for >520 chars.
    text = prepare_tts_text(req.text, req.clip)
    if not req.clip and text != req.text:
        raise HTTPException(500, "TTS clip=false shortened text — this is a product bug")
    provider = get_voice_provider(None if req.provider in (None, "auto") else req.provider)
    if not provider.available():
        raise HTTPException(
            503,
            f"Voice provider '{provider.name}' is not configured. Add the API key, or use the "
            "browser speech fallback in the client.",
        )
    try:
        audio = provider.synthesize(text, voice_id=req.voice_id, clip=req.clip,
                                    **({"language": req.language} if req.language and provider.name == "sarvam" else {}))
    except TypeError:
        audio = provider.synthesize(text, voice_id=req.voice_id, clip=req.clip)
    except Exception as exc:
        raise HTTPException(502, f"voice synthesis failed: {exc}")
    return Response(content=audio, media_type="audio/mpeg")


class STTRequest(BaseModel):
    provider: str = "auto"


@router.post("/stt")
def stt(_req: STTRequest) -> dict:
    return {
        "available": False,
        "detail": "Server STT is optional. Use the browser Web Speech API, or configure a realtime provider.",
    }
