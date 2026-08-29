"""Pytest fixtures: isolated SQLite DB + bootstrapped content + TestClient."""
from __future__ import annotations

import os
import tempfile

import pytest

# Point the app at a throwaway SQLite DB BEFORE importing the app/config.
_TMP_DB = os.path.join(tempfile.gettempdir(), "ata_test.db")
if os.path.exists(_TMP_DB):
    os.remove(_TMP_DB)
os.environ["DATABASE_URL"] = f"sqlite:///{_TMP_DB}"
os.environ["TUTOR_ENGINE"] = "offline"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    # Context manager triggers startup -> init_db + bootstrap (ingest/seed/questions).
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def db_session():
    from app.db import SessionLocal

    s = SessionLocal()
    yield s
    s.close()
