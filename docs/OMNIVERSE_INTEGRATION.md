# Omniverse / external renderer integration

## One state engine, many renderers
There is exactly one simulation authority — the `TwinStateEngine`. The web 2D twins and any external
renderer consume the **same** state, so behavior can never diverge.

```mermaid
flowchart TD
  UI[Web app controls] -->|inputs| API[/api/twins/{slug}/simulate/]
  API --> ENG[TwinStateEngine]
  ENG --> WEB[Web 2D twin + charts]
  ENG --> SSE[/api/twins/{slug}/stream (SSE)/]
  SSE --> BR[Omniverse bridge / external renderer]
  BR --> KIT[Omniverse Kit + OpenUSD]
```

## Bridge contract
- **State shape:** the JSON returned by `simulate` (inputs + outputs + `evidence_type`
  = `SIMULATED_RESULT`). Example fields for the evasion twin: `attack_success_rate`, `l2_distortion`,
  `queries_used`, `detectability`.
- **Transport:** `GET /api/twins/{slug}/stream` is a Server-Sent Events channel (hello + heartbeat
  today) that an external process subscribes to; extend it to push each new `TwinRun` state.
- **Direction:** controls flow web → engine; state flows engine → all renderers. The renderer is a
  *view*, never a second source of truth.

## Visual language (when a renderer is attached)
Every visual must teach something (spec §48): request packets moving through gateway → auth → routing
map naturally to attack queries hitting a model; prefill/decode-style states map to
white-box/black-box phases; KV blocks map to cached surrogate queries; saturation/queues map to query
budgets and detection. Nothing is decorative.

## Status
No Omniverse repo was supplied (see [omniverse-repo-analysis.md](omniverse-repo-analysis.md)), so the
bridge is a documented contract plus the working SSE endpoint — not a faked 3D scene. The web twins
are fully functional today.
