# Experiments (real attack telemetry)

Turn real measurements into learning. Everything imported is stored as `ACTUAL_RUN` and the raw
payload is never overwritten.

## Import (`app/experiments/importer.py`)
- Formats: JSON (flat, list, or `{"results": [...]}` ART-style) and CSV.
- Metrics are normalized into a common vocabulary via aliases (e.g. `asr`/`success_rate` →
  `attack_success_rate`, `l2_norm` → `l2_distortion`, `agreement` → `fidelity`, `roc_auc` → `auc`).
- Non-metric fields (model, precision, dataset, gpu_count, engine, concurrency, epsilon, …) are kept
  as metadata for confounder detection.
- API: `POST /api/experiments/import`, `GET /api/experiments`.

## Comparison workbench (`app/experiments/compare.py`)
`POST /api/experiments/compare` reports per-metric deltas and % change, marks which run is "better"
(direction-aware: higher is better for ASR/fidelity/accuracy/AUC; lower for queries/L2/L∞/latency),
and **detects confounders** — differing model, GPU/count, dataset, precision, engine, concurrency,
cache state, worker count, attack, or ε — with the explicit caveat that differences may be caused by
those confounders, not the change you intended to study. Where `gpu_count` is present, it computes
per-GPU normalized throughput.

## Explainer (`explain_experiment`)
`GET /api/experiments/{id}/explain` returns a structured explanation: **what happened** (facts only),
**likely explanations** (hypotheses), **alternative explanations** (confounders), **what to check
next**, and **course connection** — never presenting correlation as proven causality.

## In the UI
The Experiments page lets you paste JSON/CSV, import, compare two runs (with confounder warnings), and
open the explainer — all clearly badged `ACTUAL_RUN`, visually distinct from twin `SIMULATION`s.
