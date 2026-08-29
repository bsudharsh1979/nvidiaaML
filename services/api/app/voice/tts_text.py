"""TTS text policy: clip=false must NEVER shorten the payload (walkthrough regression)."""

from __future__ import annotations

# Historical bug: a tutor clip heuristic truncated walkthrough audio around 520 chars.
_LEGACY_CLIP = 520


def prepare_tts_text(text: str, clip: bool) -> str:
    """If clip is false, return the full text unchanged (no slice, no heuristic)."""
    if not clip:
        return text
    # Optional clip is only for short UI chirps, never for lectures.
    if len(text) <= 4000:
        return text
    return text[:4000]


def elevenlabs_voice_settings() -> dict:
    return {"stability": 0.55, "similarity_boost": 0.75, "style": 0.0, "use_speaker_boost": True}
