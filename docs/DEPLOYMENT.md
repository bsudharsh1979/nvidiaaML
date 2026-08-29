# Deployment

Deployment concerns are separated so the web app, API, and NVIDIA runtime scale independently.

## Local (Docker Compose)
```bash
cp .env.example .env      # optional keys
docker compose up --build # Postgres(pgvector) + API + web
```
- Web: http://localhost:3000 · API docs: http://localhost:8000/docs
- The API image installs `psycopg` and uses the compose `DATABASE_URL`; the web image is a Next.js
  standalone build proxying `/api/*` to the `api` service.

## Web → Vercel
Root directory `apps/web`, set `API_PROXY_URL` to your API URL. See
[`deploy/vercel/README.md`](../deploy/vercel/README.md).

## API + web → Modal

Two apps. Full commands: [`docs/LAUNCH.md`](LAUNCH.md).

```bash
modal secret create academy-env PLACEHOLDER=1   # once; empty is fine
MODAL_MIN_CONTAINERS=1 modal deploy deploy/modal/modal_app.py
NEXT_PUBLIC_API_BASE=<api URL> MODAL_MIN_CONTAINERS=1 modal deploy deploy/modal/modal_web.py
```

After live verify, redeploy with `MODAL_MIN_CONTAINERS=0` so idle containers scale to zero.

The legacy file `deploy/modal/app.py` exits and points here. Set `DATABASE_URL` and any provider
keys on secret `academy-env`. While SQLite is the store, `MODAL_MAX_CONTAINERS` defaults to 1.

## NVIDIA runtime (NIM / NVCF / Omniverse)
Kept separate under [`deploy/nvidia/`](../deploy/nvidia/README.md). Point the API at a NIM endpoint
with `TUTOR_ENGINE=nim` + `NIM_BASE_URL`. Omniverse streaming is documented in
[`docs/nvidia-omniverse-deployment.md`](nvidia-omniverse-deployment.md) and is not required for the
core app.

## Production notes
- Use PostgreSQL (`DATABASE_URL=postgresql+psycopg://…`); the `pgvector` image is provided for future
  native vector search (embeddings are stored as JSON today and can be migrated).
- Put auth + rate limiting in front of the API; set `CORS_ORIGINS`.
- Run `POST /api/admin/bootstrap` once after first deploy if you disable auto-bootstrap.
