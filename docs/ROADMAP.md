# Roadmap

## Complete & working today
- Ingestion + provenance (notebooks/scripts; PDF/PPTX ready), evidence model, hybrid search.
- Concept graph (31 concepts, 3 depths, 45 edges) with source links.
- Offline source-grounded tutor + OpenAI/NIM adapters; Course/Research modes; citations; teach-back.
- Explainable mastery, FSRS review, diagnostic, misconception engine, "Why am I wrong?".
- 108-question source-grounded Q&A bank (with answers) across all 9 sections.
- 9 attack/defense digital twins on one canonical engine; predict-first active learning; sweeps.
- Experiment import (JSON/CSV/ART) + comparison with confounder detection + explainer.
- Full Next.js UI (no dead nav), dark/light, responsive; provider status board.
- docker-compose, Vercel/Modal/NVIDIA scaffolding; 49 backend tests; docs.

## Strongest next increments
1. **Expand the Q&A bank** toward the spec's larger targets via the existing loader/validator, and
   add an LLM-assisted generator gated by the content-integrity checks.
2. **Live OpenAI/NIM/ElevenLabs/Sarvam/Perplexity** end-to-end runs (wired behind keys today) with
   streaming + real "how served" TTFT/TPOT.
3. **pgvector native search** on Postgres (embeddings already stored; migrate the column + index).
4. **Sandboxed notebook execution** (opt-in, isolated) to move `EXPECTED_RESULT` → `ACTUAL_RUN`.
5. **External 3D / Omniverse renderer** driven by the existing `TwinStateEngine` SSE bridge.
6. **Real telemetry → twin** ingestion (Prometheus/Grafana/DCGM/vLLM) normalized into the engine.
7. **Playwright CI** and frontend component tests in the pipeline.
8. **Multi-course + org/cohort/instructor** surfaces (architected for; see COMMERCIALIZATION).

## Known limitations (stated honestly)
- Twin outputs are pedagogical `SIMULATED_RESULT`s, not measurements.
- The offline embedding is deterministic but not semantically rich; enable a real embedding provider
  for stronger retrieval.
- No Omniverse/OpenUSD repo was supplied, so the 3D twin is a documented bridge, not a live scene.
