"""Smoke tests for the main API surface (no dead endpoints)."""
from __future__ import annotations

import pytest

ENDPOINTS = [
    "/api/health",
    "/api/providers",
    "/api/sources",
    "/api/concepts",
    "/api/concepts/graph",
    "/api/twins",
    "/api/lessons",
    "/api/questions/stats",
    "/api/progress/home",
    "/api/progress/resume",
    "/api/progress/cost",
    "/api/review/due",
    "/api/assessment/arena",
    "/api/assessment/levels",
    "/api/diagnostic",
    "/api/admin/content-integrity",
    "/api/voice/status",
    "/api/notebooks",
    "/api/risks",
    "/api/setup",
    "/api/search?q=evasion",
    "/api/learning/reviews/due",
]


@pytest.mark.parametrize("path", ENDPOINTS)
def test_get_endpoint_ok(client, path):
    r = client.get(path)
    assert r.status_code == 200, f"{path} -> {r.status_code}"
    assert r.json() is not None


def test_concept_detail_has_three_depths(client):
    r = client.get("/api/concepts/carlini-wagner")
    assert r.status_code == 200
    body = r.json()
    for depth in ("school", "engineer", "research"):
        assert body["explanations"][depth]


def test_twin_detail_has_controls_and_metrics(client):
    r = client.get("/api/twins/evasion-budget")
    body = r.json()
    assert len(body["controls"]) > 0
    assert len(body["metrics"]) > 0


def test_provider_status_board(client):
    body = client.get("/api/providers").json()
    names = {p["provider"] for p in body["intelligence_and_research"]}
    assert "Offline tutor" in names
    # Offline is always connected so the core app works with no keys.
    offline = next(p for p in body["intelligence_and_research"] if p["provider"] == "Offline tutor")
    assert offline["connected"] is True
