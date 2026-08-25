# Testing

## Backend (pytest) — `services/api/tests`
```bash
cd services/api && python -m pytest       # 49 tests, ~2s, no network/keys
```
Coverage:
- **Evidence integrity** (`test_evidence_integrity.py`) — simulations never labeled actual;
  imports are `ACTUAL_RUN` with raw preserved; every concept sourced; every question has an answer +
  provenance; Course Mode discloses unsupported questions; tutor answers carry citations.
- **Twin boundaries** (`test_twin_boundaries.py`) — boundary inputs across all 9 twins produce no
  NaN/Inf/negative/impossible values; rates ≤ 1; open-box uses 0 queries; closed-box spends queries;
  distillation is flagged as gradient masking; sweep series are finite.
- **Questions & learning** (`test_questions_and_learning.py`) — exact + partial grading, the
  "Why am I wrong?" payload on misses, mastery rises with good evidence, review cards created and
  gradeable, ingestion preserved notebooks without execution, diagnostic flow, and experiment
  comparison confounder detection.
- **API smoke** (`test_api_smoke.py`) — every main endpoint returns 200 with the expected shape;
  concept detail exposes three depths; provider status board shows the offline tutor connected.

Tests run against an isolated temp SQLite DB and bootstrap real content (ingest + seed + Q&A) via the
FastAPI startup event.

## Frontend
```bash
cd apps/web && npm run build              # type-checks + compiles all 16 routes
```

## End-to-end (Playwright) — `tests/e2e`
A smoke spec drives the running app through the core flows (home, twin simulate, tutor ask, practice
submit). Run with both servers up:
```bash
cd tests/e2e && npm install && npx playwright test
```

## Manual verification
The full UI walkthrough (home → twin predict/run/sweep → tutor citations → concept map → practice
"why wrong" → notebook studio → assessment grading → dark/light) has been exercised end-to-end
against the live stack.
