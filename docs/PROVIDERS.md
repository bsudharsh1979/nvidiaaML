# Providers

The core app depends on **interfaces**, never a vendor. All external providers are optional; the
platform runs fully offline by default and **never silently switches providers** — fallbacks are
disclosed.

## Intelligence (tutor) — `app/providers/`
- `OfflineDeterministicProvider` (default) — composes answers strictly from retrieved course
  evidence; zero keys, reproducible, source-grounded.
- `OpenAIProvider` — activates with `OPENAI_API_KEY`; uses chat completions.
- `NvidiaNIMProvider` — activates with `NIM_BASE_URL` (OpenAI-compatible `/v1/chat/completions`),
  optional `NVIDIA_API_KEY`.

Select the engine per request (`engine: offline|openai|nim`) or globally with `TUTOR_ENGINE`. If a
requested engine is offline, the API answers with the offline tutor and returns a
`provider_disclosure` message. Every call records a `ProviderTrace` (provider, model, tokens,
latency, tokens/sec, trace id) surfaced in the "How this answer was served" panel and the cost
dashboard.

## Voice — `app/voice/providers.py`
`ElevenLabsVoiceProvider` (premium TTS, barge-in), `SarvamVoiceProvider` (Indic languages,
translation/transliteration), `OpenAIRealtimeVoiceProvider` (optional realtime). All optional; the
client falls back to the browser's built-in speech synthesis when none is configured. See
[VOICE_ARCHITECTURE](VOICE_ARCHITECTURE.md).

## Research — `app/research/perplexity.py`
`PerplexityResearchProvider` is used **only** in Research Mode, only when `PERPLEXITY_API_KEY` is
set, and results are labeled `EXTERNAL_RESEARCH` — never overwriting the course explanation.

## Embeddings — `app/retrieval/embeddings.py`
`LocalHashingEmbedding` (default, offline) or `OpenAIEmbedding` (`EMBEDDING_PROVIDER=openai`).

## Status board
`GET /api/providers` returns a live status board (Connected / Offline / Not configured) shown on the
Providers & Settings page. The core app keeps working if every optional provider fails.
