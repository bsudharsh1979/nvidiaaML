# Voice architecture

Voice is always **optional** and never blocks startup.

## Providers (`app/voice/providers.py`)
- **ElevenLabs** (`ElevenLabsVoiceProvider`) — default premium TTS; capabilities include streaming
  and barge-in. Enabled by `ELEVENLABS_API_KEY` (+ optional `ELEVENLABS_VOICE_ID`).
- **Sarvam** (`SarvamVoiceProvider`) — Indian English + Indic languages, translation, and
  transliteration (e.g. "explain in Tamil but keep the technical terms in English"). Enabled by
  `SARVAM_API_KEY`. Not required for startup.
- **OpenAI Realtime** (`OpenAIRealtimeVoiceProvider`) — optional realtime adapter; interface present,
  activated by `OPENAI_API_KEY`.

## API
- `GET /api/voice/status` — capabilities + connection state per provider, plus the fallback note.
- `POST /api/voice/tts` — returns `audio/mpeg` from the selected/available provider; returns a clear
  `503` with guidance when nothing is configured.

## Client behavior (design)
The learner can interrupt a long explanation (barge-in): the client stops playback and sends the new
turn. When no provider is configured, the UI falls back to the browser's `SpeechSynthesis` and text,
so the experience degrades gracefully rather than breaking.

## Testing
Voice is verified for graceful "not configured" behavior and provider selection; synthesis calls are
guarded so the suite never requires network/keys.
