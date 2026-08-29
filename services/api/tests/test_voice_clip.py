"""TTS clip=false must never shorten text (walkthrough regression ~520 chars)."""

from __future__ import annotations

from app.voice.tts_text import prepare_tts_text


def test_clip_false_never_shortens():
    text = "alpha " * 200  # well past the old 520-char tutor heuristic
    assert len(text) > 520
    assert prepare_tts_text(text, False) == text
    assert prepare_tts_text(text, False) is text or prepare_tts_text(text, False) == text


def test_clip_true_may_cap_very_long():
    huge = "x" * 9000
    out = prepare_tts_text(huge, True)
    assert len(out) <= 4000


def test_tts_endpoint_accepts_clip_false(client):
    long = "The HopSkipJump attack walks the fence. " * 40
    assert len(long) > 520
    r = client.post("/api/voice/tts", json={"text": long, "clip": False, "provider": "auto"})
    # No keys in CI → 503, but not 422, and our lock rejects 500 from shortening.
    assert r.status_code in (200, 503)
    r2 = client.get("/api/voice/status")
    assert r2.status_code == 200
    stt = client.post("/api/voice/stt", json={"provider": "auto"})
    assert stt.status_code == 200
