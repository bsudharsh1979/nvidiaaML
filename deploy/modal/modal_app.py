"""Adversarial Twin Academy API on Modal.

Deploy:
    MODAL_MIN_CONTAINERS=1 modal deploy deploy/modal/modal_app.py

Pins to one container while SQLite is the store (max_containers default 1) and
allows concurrent in-container requests.
"""

from __future__ import annotations

import os
import pathlib
import sys

import modal

REPO_ROOT = pathlib.Path(__file__).resolve().parents[2]

MIN = int(os.environ.get("MODAL_MIN_CONTAINERS", "0"))
MAX = int(os.environ.get("MODAL_MAX_CONTAINERS", "1"))

_SERVICES_IGNORE = [
    "**/__pycache__",
    "**/.pytest_cache",
    "**/*.pyc",
    "**/*.egg-info",
    "**/*.egg-info/**",
    "**/*.db",
    "**/*.sqlite3",
    ".venv",
    "**/.venv",
]

image = (
    modal.Image.debian_slim(python_version="3.12")
    .pip_install_from_requirements(str(REPO_ROOT / "services/api/requirements.txt"))
    .pip_install("psycopg[binary]==3.2.3")
    # copy=True is required so subsequent run_commands (pip install twin-engine) see the tree.
    .add_local_dir(str(REPO_ROOT / "services"), "/root/services", ignore=_SERVICES_IGNORE, copy=True)
    .add_local_dir(str(REPO_ROOT / "course-materials"), "/course-materials", copy=True)
    .run_commands("pip install /root/services/twin-engine")
)

app = modal.App("adversarial-twin-academy-api")


@app.function(
    image=image,
    secrets=[modal.Secret.from_name("academy-env", required_keys=[])],
    min_containers=MIN,
    max_containers=MAX,
    scaledown_window=300,
)
@modal.concurrent(max_inputs=100)
@modal.asgi_app()
def api():
    os.makedirs("/data", exist_ok=True)
    os.environ.setdefault("COURSE_MATERIALS_DIR", "/course-materials")
    os.environ.setdefault("CONTENT_DIR", "/root/services/api/content")
    os.environ.setdefault("DATABASE_URL", "sqlite:////data/academy.db")
    sys.path.insert(0, "/root/services/api")
    from app.main import app as fastapi_app  # noqa: WPS433

    return fastapi_app
