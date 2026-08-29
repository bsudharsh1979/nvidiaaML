"""Adversarial Twin Academy web (Next.js standalone) on Modal.

Requires NEXT_PUBLIC_API_BASE at deploy time (the live API URL from modal_app.py).

    NEXT_PUBLIC_API_BASE=https://...modal.run MODAL_MIN_CONTAINERS=1 \\
      modal deploy deploy/modal/modal_web.py
"""

from __future__ import annotations

import os
import pathlib
import subprocess
import sys

import modal

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

API_BASE = os.environ.get("NEXT_PUBLIC_API_BASE", "").strip()
if not API_BASE:
    sys.exit(
        "NEXT_PUBLIC_API_BASE must be set before deploying modal_web.py.\n"
        "Deploy the API first, then:\n"
        "  NEXT_PUBLIC_API_BASE=<api url from modal_app.py> "
        "MODAL_MIN_CONTAINERS=1 modal deploy deploy/modal/modal_web.py"
    )

MIN = int(os.environ.get("MODAL_MIN_CONTAINERS", "0"))
MAX = int(os.environ.get("MODAL_MAX_CONTAINERS", "1"))

# Never bake local node_modules / .next — they are huge and host-specific.
_WEB_IGNORE = [
    "node_modules",
    "node_modules/**",
    ".next",
    ".next/**",
    ".git",
    "*.log",
    ".env",
    ".env.local",
    ".DS_Store",
]

image = (
    modal.Image.from_registry("node:22-bookworm-slim", add_python="3.12")
    .env(
        {
            "NEXT_PUBLIC_API_BASE": API_BASE,
            "NEXT_TELEMETRY_DISABLED": "1",
        }
    )
    # copy=True so npm ci / next build run against the tree. Do NOT set NODE_ENV=production
    # here — npm ci would omit devDependencies (typescript, tailwind) and the build would fail.
    .add_local_dir(str(REPO_ROOT / "apps/web"), "/app", ignore=_WEB_IGNORE, copy=True)
    .run_commands(
        "cd /app && npm ci",
        "cd /app && npm run build",
        "mkdir -p /app/.next/standalone/.next && "
        "cp -r /app/.next/static /app/.next/standalone/.next/static && "
        "cp -r /app/public /app/.next/standalone/public",
    )
)

app = modal.App("adversarial-twin-academy-web")


@app.function(
    image=image,
    secrets=[modal.Secret.from_name("academy-env", required_keys=[])],
    min_containers=MIN,
    max_containers=MAX,
    scaledown_window=300,
)
@modal.concurrent(max_inputs=100)
@modal.web_server(port=3000)
def web():
    os.chdir("/app/.next/standalone")
    env = os.environ.copy()
    env["PORT"] = "3000"
    env["HOSTNAME"] = "0.0.0.0"
    env["NODE_ENV"] = "production"
    env["NEXT_PUBLIC_API_BASE"] = API_BASE
    subprocess.Popen(["node", "server.js"], env=env)
