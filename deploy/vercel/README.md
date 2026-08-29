# Deploying the web app to Vercel

The frontend (`apps/web`) is a standard Next.js app and deploys to Vercel with no changes.

## Steps
1. Import the repo in Vercel and set the **Root Directory** to `apps/web`.
2. Add an environment variable `API_PROXY_URL` pointing at your deployed API
   (e.g. the Modal or Docker/FastAPI URL): `https://your-api.example.com`.
   The app proxies `/api/*` to this origin (see `apps/web/next.config.mjs`).
3. Deploy. Vercel auto-detects Next.js; `apps/web/vercel.json` pins the framework.

## Notes
- The web app has no secrets of its own; all provider keys live on the API service.
- For a same-origin setup, you can instead host the API behind the same domain and drop the
  rewrite. The rewrite exists so local dev and split deploys both work.
