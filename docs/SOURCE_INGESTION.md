# Source ingestion

The ingestion pipeline (`app/ingestion/`) discovers and parses everything under
`/course-materials` — **filenames are not hard-coded** — and never executes any code.

## What it parses
- **Notebooks (`.ipynb`)** via `nbformat` (falls back to raw JSON). For each cell it stores the
  type, source (verbatim), stored outputs, execution count, section heading, and extracted
  `signals` (shell commands, imports, k8s manifests, references, exercise placeholders, and a flag
  for sensitive commands such as `kubectl`/`docker`/`rm`). It builds retrievable `SourceSpan`s for
  markdown, code, and each stored output.
- **Scripts (`.py`)** as code spans.
- **PDF (`.pdf`)** via PyMuPDF and **PPTX (`.pptx`)** via python-pptx — *optional* dependencies
  (`requirements-optional.txt`). If they aren't installed or no such files exist, ingestion simply
  skips them. Drop slides in later and they are picked up automatically.

## Safety
Notebook code is treated as **educational content and is never executed** (spec §19). Sensitive
commands are statically flagged for display (with a "⚠ not executed" chip in the UI) but never run.
Real execution would require an explicit, sandboxed future feature. See [SECURITY](SECURITY.md).

## Provenance
Every span carries a pointer: `{source_type, file, cell_index|page, section}`. This is what powers
"View Source" jumps and tutor citations. Concepts and questions reference the same provenance shape.

## Idempotency & performance
Re-ingesting is safe: artifacts are upserted by path and skipped when the content hash is unchanged
(so unchanged embeddings are not recomputed). The API auto-runs ingestion on first startup when the
database is empty (`bootstrap`).

## Running it
- Automatic on first API startup (empty DB).
- Manual: `POST /api/admin/ingest`, `POST /api/admin/seed`, `POST /api/admin/load-questions`, or
  `POST /api/admin/bootstrap` for all three.
