"""Deterministic sha1 ids survive rebuilds; filename lookup works."""

from __future__ import annotations

import os
import tempfile

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.ids import artifact_id, looks_like_sha1, span_id
from app.ingestion.pipeline import ingest_all
from app.models import SourceArtifact, SourceSpan
from app.db import Base


def test_notebook_ids_are_sha1_of_relative_path(client):
    nbs = client.get("/api/notebooks").json()["notebooks"]
    flag = next(n for n in nbs if n["filename"] == "1_evasion-open-box.ipynb")
    assert looks_like_sha1(flag["id"])
    assert flag["id"] == artifact_id("notebooks/1_evasion-open-box.ipynb")
    a = client.get(f"/api/notebooks/{flag['id']}").json()
    b = client.get(f"/api/notebooks/{flag['id']}").json()
    assert a["id"] == b["id"] == flag["id"]
    by_name = client.get("/api/notebooks/1_evasion-open-box.ipynb").json()
    assert by_name["id"] == flag["id"]
    src = client.get(f"/api/sources/{flag['id']}").json()
    assert src["filename"] == "1_evasion-open-box.ipynb"


def test_ids_identical_across_two_fresh_databases():
    ids = []
    for _ in range(2):
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        try:
            engine = create_engine(f"sqlite:///{path}")
            Base.metadata.create_all(engine)
            Session = sessionmaker(bind=engine)
            db = Session()
            ingest_all(db)
            arts = list(db.scalars(select(SourceArtifact).order_by(SourceArtifact.filename)))
            ids.append({a.filename: a.id for a in arts})
            spans = list(db.scalars(select(SourceSpan)))
            assert spans
            assert all(looks_like_sha1(s.id) for s in spans[:5])
            db.close()
            engine.dispose()
        finally:
            os.remove(path)
    assert ids[0] == ids[1]
    assert ids[0]["1_evasion-open-box.ipynb"] == artifact_id("notebooks/1_evasion-open-box.ipynb")


def test_span_id_formula():
    aid = artifact_id("notebooks/1_evasion-open-box.ipynb")
    assert span_id(aid, "cell:4", "markdown", 0) == span_id(aid, "cell:4", "markdown", 0)
    assert span_id(aid, "cell:4", "markdown", 0) != span_id(aid, "cell:4", "markdown", 1)
