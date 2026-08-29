# Architecture

## Monorepo layout
```
apps/web            Next.js 14 (App Router) + TypeScript + Tailwind — the learning UI
services/api        FastAPI + SQLAlchemy 2.0 + Pydantic v2 — the engine
  app/
    ingestion/      parse notebooks/scripts/PDF/PPTX -> artifacts, cells, spans (provenance)
    retrieval/      offline embeddings + hybrid (BM25 + semantic) search
    concepts/       (models live in models/) knowledge graph
    tutor/          intent detection, grounded composition, Course/Research modes
    mastery/        explainable evidence-weighted mastery
    review/         FSRS spaced repetition
    questions/      Q&A loader + grading + "why wrong"
    twins/          the canonical TwinStateEngine (attack/defense simulators)
    experiments/    ACTUAL_RUN importer + comparison + explainer
    providers/      tutor provider abstraction (offline / OpenAI / NIM) + status board
    voice/          voice provider abstraction (ElevenLabs / Sarvam / OpenAI Realtime)
    research/       Perplexity research provider
    routers/        FastAPI routers (one per domain)
    seed/           curated, source-grounded content (concepts, twins, lessons, misconceptions)
  content/questions curated Q&A bank (JSON per section)
course-materials    the NVIDIA notebooks + scripts (source of truth)
deploy/             docker / modal / vercel / nvidia
docs/               this documentation set
```

## Key decisions
- **Runs anywhere.** SQLite by default (zero-config), PostgreSQL + `pgvector` via `DATABASE_URL`.
  Embeddings are a deterministic offline hashing vectorizer by default (no network); swap to a
  real provider with `EMBEDDING_PROVIDER=openai`. The tutor defaults to a source-grounded offline
  provider so the whole app works with **no API keys**.
- **Provider abstraction.** The codebase depends on interfaces (`TutorModelProvider`,
  `VoiceProvider`, `EmbeddingProvider`, research provider), never a vendor. Optional providers
  activate when keys are present and are disclosed in the "How this answer was served" panel.
- **Single source of simulation truth.** One `TwinStateEngine` (pure Python, numpy-light) powers
  the web twins, charts, explanations, and the SSE bridge for an external renderer. No duplicated
  simulation logic.
- **Evidence-first.** Every result carries an evidence type; simulations are never rendered as
  measurements (see [EVIDENCE_MODEL](EVIDENCE_MODEL.md)).

## Data model (SQLAlchemy)
`Course, SourceArtifact, NotebookCell, SourceSpan` (provenance) · `Concept, ConceptEdge,
LearningObjective, Lesson, Misconception` (knowledge) · `User, MasteryState, Question,
QuestionAttempt, ReviewItem, LearnerPrediction, Note` (learner) · `TutorSession, TutorMessage,
ProviderTrace` (tutor) · `DigitalTwin, TwinRun` (twins) · `Experiment, EvidenceArtifact`
(real evidence). Embeddings are stored as JSON so the schema is identical on SQLite and Postgres;
on Postgres the `SourceSpan.embedding` column can later be migrated to a native `vector` type.

## Request flow (tutor)
`question → intent → concept detection (alias-driven) → hybrid retrieval of source spans →
grounded composition (offline) or grounded prompt (OpenAI/NIM) → answer + evidence label +
citations + ProviderTrace telemetry`. Course Mode uses only supplied sources; Research Mode may
add clearly-labeled `EXTERNAL_RESEARCH` and never overwrites the course explanation.

## Frontend
App Router pages map 1:1 to the nav. Client components fetch the API via a Next.js rewrite proxy
(`/api/* → API_PROXY_URL`) sending an `X-Learner` header (zero-auth multi-learner demo). Charts and
the concept graph are dependency-free SVG components so the app builds anywhere.
