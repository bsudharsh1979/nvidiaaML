"""Deploy the Adversarial Twin Academy API on Modal (serverless / burst compute).

Usage:
    pip install modal
    modal deploy deploy/modal/app.py

This serves the FastAPI app as a Modal ASGI endpoint. Suitable for the Python API, source
parsing, and offline generation. GPU experiment workers can be added as separate Modal
functions later. The core app remains portable — it is NOT locked to Modal (plain Docker/
uvicorn works identically).
"""
from __future__ import annotations

import pathlib

import modal

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install_from_requirements(str(REPO_ROOT / "services/api/requirements.txt"))
    .pip_install("psycopg[binary]==3.2.3")
    # Ship the API code and the course materials (source of truth).
    .add_local_dir(str(REPO_ROOT / "services/api/app"), "/root/app")
    .add_local_dir(str(REPO_ROOT / "services/api/content"), "/root/content")
    .add_local_dir(str(REPO_ROOT / "course-materials"), "/course-materials")
)

app = modal.App("adversarial-twin-academy")


@app.function(
    image=image,
    # Set secrets in the Modal dashboard; all are optional (offline default works).
    secrets=[modal.Secret.from_name("ata-secrets", required_keys=[])] if False else [],
    min_containers=0,
)
@modal.asgi_app()
def api():
    import os

    os.environ.setdefault("COURSE_MATERIALS_DIR", "/course-materials")
    os.environ.setdefault("CONTENT_DIR", "/root/content")
    # For production, set DATABASE_URL (e.g. a managed Postgres) via a Modal Secret.
    from app.main import app as fastapi_app  # noqa: WPS433

    return fastapi_app
