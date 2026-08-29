# NVIDIA Omniverse streaming deployment (optional)

This describes how an external Omniverse renderer *would* be deployed to consume the platform's
shared twin state. It is intentionally decoupled from the core web/API deployment — the learning app
never requires an Omniverse runtime.

## Components
- **Omniverse Kit app** with a small extension that opens an SSE connection to
  `GET {API}/api/twins/{slug}/stream` and maps incoming state onto a USD stage.
- **Streaming**: NVIDIA Omniverse Streaming or NVIDIA Cloud Functions (NVCF) to deliver the rendered
  view to browsers.

## Container/config scaffolding
Keep this under `deploy/nvidia/` (separate from `docker-compose.yml`). A minimal outline:

```yaml
# deploy/nvidia/omniverse-streaming.example.yaml  (illustrative)
services:
  omniverse-kit:
    image: nvcr.io/nvidia/omniverse/kit:<tag>   # requires NGC auth + GPU
    environment:
      ATA_API_URL: https://your-api.example.com
      ATA_TWIN_SLUG: evasion-budget
    # GPU + streaming ports configured per your Omniverse/NVCF setup
```

## Steps (when a Kit repo is available)
1. Inspect the Kit app (extensions, USD stages, existing state architecture) — see
   [omniverse-repo-analysis.md](omniverse-repo-analysis.md).
2. Add an extension that subscribes to the SSE bridge and updates stage prims from twin state.
3. Deploy behind Omniverse Streaming / NVCF; set `ATA_API_URL` to the API and choose a twin slug.
4. Keep credentials (`NVCF_API_KEY`, NGC) in the NVIDIA deployment environment, never in the web app.

## Why it's optional
Adversarial ML is not a physical-plant domain; the interactive 2D twins already teach the concepts
faithfully. A 3D renderer is an enhancement, enabled without touching the simulation engine.
