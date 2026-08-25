# Adversarial Twin Academy

**A digital-twin technical learning platform for adversarial machine learning & AI security.**

The first (and flagship) course is **NVIDIA — Exploring Adversarial Machine Learning**: evasion,
model extraction, model inversion, membership inference, data poisoning, and LLM security. The
platform teaches the *actual supplied NVIDIA notebooks* through AI tutoring, active learning,
notebook walkthroughs, interactive attack/defense simulators ("digital twins"), real-experiment
analysis, assessment, and adaptive mastery.

This is **not** a PDF chatbot, an LMS clone, flashcards, or a static notebook viewer. The defining
experience is:

> **Learn → Predict → Experiment → Observe → Explain → Diagnose → Practice → Prove Mastery**

By the end, a learner should be able to *explain, troubleshoot, and design* attacks and defenses —
not merely recall definitions.

## Screenshots

| Home dashboard | Flagship evasion twin | Grounded AI tutor |
| --- | --- | --- |
| ![Home](/opt/cursor/artifacts/screenshots/01-home.webp) | ![Twin](/opt/cursor/artifacts/screenshots/02-evasion-twin.webp) | ![Tutor](/opt/cursor/artifacts/screenshots/03-tutor.webp) |

| Concept map | "Why am I wrong?" | Notebook studio |
| --- | --- | --- |
| ![Concepts](/opt/cursor/artifacts/screenshots/04-concept-map.webp) | ![Why wrong](/opt/cursor/artifacts/screenshots/05-why-wrong.webp) | ![Notebooks](/opt/cursor/artifacts/screenshots/06-notebook-studio.webp) |

## Five-minute local launch

### Option A — Docker (everything, one command)
```bash
cp .env.example .env        # optional: add API keys; the demo needs none
docker compose up --build
# Web:  http://localhost:3000
# API:  http://localhost:8000/docs
```

### Option B — no Docker (this repo's dev setup)
```bash
# API (Python 3.12)
cd services/api
pip install -r requirements.txt          # add --break-system-packages if needed
uvicorn app.main:app --port 8000         # auto-ingests + seeds + loads the Q&A bank on first run

# Web (Node 22), in a second terminal
cd apps/web
npm install
API_PROXY_URL=http://127.0.0.1:8000 npm run dev
# open http://localhost:3000
```

**No API keys, GPU, Kubernetes, Omniverse, or Perplexity are required.** The core runs on SQLite,
deterministic offline embeddings, and a source-grounded offline tutor with deterministic demo data.

## Architecture

```mermaid
flowchart LR
  subgraph Web["apps/web — Next.js + TS + Tailwind"]
    UI[Home · Learn · Tutor · Concept Map · Notebooks · Twins ·
        Experiments · Practice · Review · Assessment · Progress · Sources]
  end
  subgraph API["services/api — FastAPI"]
    ING[Ingestion + provenance]
    RAG[Hybrid search / RAG]
    KG[Concept graph]
    TUT[Tutor + provider abstraction]
    MAS[Mastery + FSRS + misconceptions]
    QB[Q&A bank]
    TW[TwinStateEngine]
    EXP[Experiment import + compare]
  end
  DB[(PostgreSQL + pgvector
      or SQLite)]
  CM[/course-materials
     notebooks + scripts/]
  Prov[[OpenAI · NVIDIA NIM · ElevenLabs ·
        Sarvam · Perplexity — all optional]]

  UI -->|/api| API
  CM --> ING --> DB
  API --> DB
  TUT --> Prov
  TW -->|SSE| UI
```

```mermaid
flowchart LR
  Q[Learner question] --> C[Concept detection] --> R[Retrieve source spans]
  R --> G[Compose grounded answer] --> P[Provider: offline / OpenAI / NIM]
  P --> A[Answer + evidence label + citations + telemetry]
```

## What's implemented

- **Source ingestion & provenance** — every notebook cell / script preserved verbatim (never
  executed); citable spans with an evidence classification; PDF/PPTX supported when present.
- **Concept graph** — 31 source-grounded concepts (School / Engineer / Research depths), 45 typed
  relationships; every concept links to real notebook cells ("View Source").
- **AI tutor** — provider abstraction (offline deterministic default + OpenAI + NIM), Course vs
  Research modes, citations, teach-back, and a "How this answer was served" telemetry panel.
- **Learning engine** — explainable mastery, FSRS spaced repetition, adaptive diagnostic,
  misconception engine, and the signature **"Why am I wrong?"** feedback.
- **Q&A bank** — 108 source-grounded questions across all 9 sections, **with answers**, spanning
  11 question types and all 7 Bloom levels.
- **Digital twins** — one canonical `TwinStateEngine` powering 9 interactive attack/defense
  simulators, with predict-first active learning and sweep charts.
- **Experiments** — import real attack telemetry (JSON/CSV/ART) as `ACTUAL_RUN`; comparison
  workbench with confounder detection; experiment explainer.
- **Evidence model** — `COURSE_SOURCE`, `EXPECTED_RESULT`, `SIMULATED_RESULT`, `ACTUAL_RUN`,
  `TUTOR_INTERPRETATION`, `EXTERNAL_RESEARCH` shown as visible badges everywhere. Simulations are
  never presented as measurements (enforced by tests).

## The digital twins (attack/defense simulators)

Evasion (open-box vs closed-box, flagship) · Model extraction (query budget vs fidelity) ·
Membership inference (overfitting → leakage) · Model inversion (MIFace) · Data poisoning
(clean-label vs backdoor) · LLM prompt injection · LLM training-data extraction · Attack
optimization (Optuna/TPE) · Defense lab (robustness/accuracy trade-off, gradient masking).

## Testing
```bash
cd services/api && python -m pytest      # 49 backend tests (incl. evidence-integrity + boundaries)
cd apps/web && npm run build             # type-checks + builds all routes
```

## Deployment
- **Local:** `docker compose up` (Postgres + API + web).
- **Web → Vercel:** [`deploy/vercel/README.md`](deploy/vercel/README.md).
- **API/burst → Modal:** [`deploy/modal/app.py`](deploy/modal/app.py).
- **NVIDIA NIM / NVCF / Omniverse:** [`deploy/nvidia/README.md`](deploy/nvidia/README.md).

## Documentation
See [`docs/`](docs): [ARCHITECTURE](docs/ARCHITECTURE.md), [EVIDENCE_MODEL](docs/EVIDENCE_MODEL.md),
[SOURCE_INGESTION](docs/SOURCE_INGESTION.md), [SOURCE_GROUNDING](docs/SOURCE_GROUNDING.md),
[LEARNING_ENGINE](docs/LEARNING_ENGINE.md), [MASTERY_MODEL](docs/MASTERY_MODEL.md),
[DIGITAL_TWINS](docs/DIGITAL_TWINS.md), [QA_BANK](docs/QA_BANK.md),
[OMNIVERSE_INTEGRATION](docs/OMNIVERSE_INTEGRATION.md), [VOICE_ARCHITECTURE](docs/VOICE_ARCHITECTURE.md),
[PROVIDERS](docs/PROVIDERS.md), [EXPERIMENTS](docs/EXPERIMENTS.md), [SECURITY](docs/SECURITY.md),
[TESTING](docs/TESTING.md), [DEPLOYMENT](docs/DEPLOYMENT.md), [COMMERCIALIZATION](docs/COMMERCIALIZATION.md),
[ROADMAP](docs/ROADMAP.md).

## Commercial direction
The reusable engine is a **digital-twin technical learning platform**; adversarial ML is the
flagship course. The course loader, concept graph, twins, and Q&A bank are content-driven so other
technical subjects can be added without re-architecting. See
[COMMERCIALIZATION](docs/COMMERCIALIZATION.md).
