# Implementation Plan — Adversarial Twin Academy

> Working product name: **Adversarial Twin Academy**
> First course: **NVIDIA — Exploring Adversarial Machine Learning**
> Tagline: _A digital-twin technical learning platform for adversarial ML & AI security._

This plan adapts the "Inference Twin Academy" master specification to **this** repository's
topic (attacking and defending ML/LLM systems). The defining experience is unchanged:

> **Learn → Predict → Experiment → Observe → Explain → Diagnose → Practice → Prove Mastery**

## How the spec maps onto adversarial ML

| Spec concept | This course's realization |
| --- | --- |
| Inference telemetry ("learn through real inference") | Attack telemetry: queries used, perturbation L2/L∞, attack success rate (ASR), confidence drop, fidelity |
| Digital twins (prefill/decode, KV cache, KEDA, Dynamo…) | **Attack/defense simulators**: Evasion budget, Extraction query-budget, Membership-inference ROC, Inversion, Poisoning, Prompt-injection, Optuna optimization, Defense lab |
| Omniverse 3D twin | No Omniverse repo was supplied. We ship a **shared `TwinStateEngine`** with a documented external-renderer bridge (SSE/WS) and an honest extension doc instead of a faked 3D scene |
| Aggregated vs disaggregated (flagship twin) | **Open-box vs closed-box evasion** (flagship twin): gradient access vs query-only, ASR vs perturbation vs queries |
| NIM / OpenAI providers | Same provider abstraction; offline deterministic tutor is the zero-key default |

## Architecture

```
apps/web            Next.js + TS + Tailwind (all nav pages functional)
services/api        FastAPI + SQLAlchemy + Pydantic (domain-modular)
  ingestion  concepts  retrieval  tutor  mastery  questions
  review     twins     experiments  providers  voice  research
services/api/content  curated, source-grounded seed (concepts, Q&A, lessons, misconceptions, twin scenarios)
course-materials    the NVIDIA notebooks + scripts (source of truth)
deploy/{docker,modal,vercel,nvidia}
docs                full documentation set
tests/e2e           Playwright smoke flows
```

### Runs anywhere (no Docker required for the demo)
- **Database:** SQLite by default (zero-config, used in this environment + the offline demo).
  `DATABASE_URL` switches to PostgreSQL + `pgvector` for production (docker-compose provided).
- **Embeddings:** deterministic offline hashing-TF-IDF vectorizer by default; pluggable
  `EmbeddingProvider` for OpenAI/other. No network needed for hybrid search.
- **Tutor:** `OfflineDeterministicProvider` (retrieval-grounded, template-composed) is the
  default so the whole app works with **zero API keys**. `OpenAIProvider` / `NvidiaNIMProvider`
  activate when keys are present, and are disclosed in the "How this answer was served" panel.
- **Twins:** pure-Python analytical models (numpy-light) — no GPU, no torch at runtime.

## Evidence model (non-negotiable)
`COURSE_SOURCE`, `EXPECTED_RESULT`, `SIMULATED_RESULT`, `ACTUAL_RUN`, `TUTOR_INTERPRETATION`,
`EXTERNAL_RESEARCH` — surfaced as visible badges everywhere. Tests assert a simulation is
never labeled as an actual run, and that course claims carry a source pointer.

## Build phases (executed autonomously, committed incrementally)
1. **Foundation** — structure, DB models + migrations, ingestion + provenance, source browser,
   hybrid search, concept graph. ✅ target
2. **Learning engine** — diagnostic, explainable mastery, misconception engine, FSRS review,
   Q&A bank per section (with answers), adaptive recommendations.
3. **Tutor** — provider abstraction, Course/Research modes, RAG over source spans, citations,
   teach-back, "how this answer was served".
4. **Notebook Studio** — every notebook browsable with CODE / PLAIN ENGLISH / LINE-BY-LINE /
   WHY / WHAT SHOULD HAPPEN / HOW TO VERIFY / COMMON FAILURE tabs; stored vs expected output.
5. **Digital twins** — all attack/defense simulators on a shared engine.
6. **Experiments** — ART/JSON/CSV importer, comparison workbench, confounder detection,
   experiment explainer.
7. **Voice & research** — provider abstractions with graceful "not configured" status.
8. **Deploy & docs** — docker-compose, Vercel/Modal/NVIDIA scaffolding, full docs, README.
9. **Reviews** — adversarial, source-integrity, learning-science, security passes.

## Q&A per section (explicit requirement)
Each module ships a **grounded question bank** (`services/api/content/questions/*.json`) with:
recall, application, troubleshooting, compare/contrast, architecture, code-interpretation and
assessment-level items — **every item has an answer, an explanation, source provenance,
associated concepts, difficulty and evidence type.** Practice, Review and Assessment all draw
from this bank. See [`docs/QA_BANK.md`](QA_BANK.md).

## What is a full vertical slice vs. documented extension
- **Complete & working:** ingestion, provenance, source browser, hybrid search, concept graph,
  Q&A bank + practice/review/assessment, explainable mastery, FSRS, misconception engine,
  offline tutor with citations + Course/Research modes, all web twins on a shared engine,
  experiment import + comparison, provider status, evidence labels, docker-compose + docs + tests.
- **Scaffolded with honest limits + extension path:** live OpenAI/NIM/ElevenLabs/Sarvam/
  Perplexity calls (wired behind keys), external 3D/Omniverse renderer bridge, real sandboxed
  notebook execution (deliberately disabled for safety).

## API keys the platform can use (all optional — see `.env.example`)
`OPENAI_API_KEY`, `NIM_BASE_URL`/`NVIDIA_API_KEY`, `ELEVENLABS_API_KEY`, `SARVAM_API_KEY`,
`PERPLEXITY_API_KEY`, `LANGFUSE_*`. The core learning experience needs **none** of them.
