# NVIDIA runtime deployment (NIM · NVCF · Omniverse)

This area is kept separate from the normal web/API deployment. **None of it is required** to run
the core learning platform — it enables optional, higher-fidelity integrations.

## 1. NVIDIA NIM as the tutor engine (OpenAI-compatible)

Run a NIM locally or in your cluster, then point the API at it:

```bash
# Example: run a NIM container (requires NGC auth + a GPU)
docker run --rm --gpus all -p 8001:8000 \
  -e NGC_API_KEY=$NGC_API_KEY \
  nvcr.io/nim/meta/llama-3.1-8b-instruct:latest
```

Set on the API service:

```env
TUTOR_ENGINE=nim
NIM_BASE_URL=http://localhost:8001
NVIDIA_API_KEY=<your key>       # if the endpoint requires auth
NVIDIA_NIM_MODEL=meta/llama-3.1-8b-instruct
```

The platform speaks the OpenAI-compatible `/v1/chat/completions` API (see
`services/api/app/providers/nim.py`). If NIM is offline, the app **discloses** and falls back to
the offline tutor — it never silently switches providers.

## 2. NVIDIA Cloud Functions (NVCF)

For serverless GPU inference, wrap the NIM/model behind NVCF and set `NIM_BASE_URL` to the NVCF
invocation URL with `NVCF_API_KEY`. Keep this deployment separate from the web app.

## 3. Omniverse / external 3D twin bridge

The platform ships a single canonical `TwinStateEngine` and an SSE channel
(`GET /api/twins/{slug}/stream`) intended to drive an external renderer. See
[`docs/OMNIVERSE_INTEGRATION.md`](../../docs/OMNIVERSE_INTEGRATION.md) and
[`docs/nvidia-omniverse-deployment.md`](../../docs/nvidia-omniverse-deployment.md).

> Note: no Omniverse/OpenUSD repository was supplied with this course repo, so we ship the bridge
> contract and an honest extension path rather than a faked 3D scene. The web twins are fully
> functional today.
