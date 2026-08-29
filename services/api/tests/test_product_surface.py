"""Product-surface tests: risks, setup, twins, search, concepts scale."""

from __future__ import annotations


def test_setup_checklist(client):
    r = client.get("/api/setup")
    assert r.status_code == 200
    body = r.json()
    assert body["zero_key_demo"] is True
    ids = {c["id"] for c in body["checks"]}
    assert "offline-core" in ids
    assert "elevenlabs" in ids


def test_risks_catalog(client):
    r = client.get("/api/risks")
    assert r.status_code == 200
    body = r.json()
    assert body["total"] >= 15
    assert all({"leading_signal", "spot_it_live", "mitigation", "twin_drill"} <= set(x) for x in body["risks"])


def test_eleven_twins_including_incident_and_radar(client):
    twins = client.get("/api/twins").json()["twins"]
    slugs = {t["slug"] for t in twins}
    assert 8 <= len(slugs) <= 12
    assert "incident-diagnosis" in slugs
    assert "risk-radar" in slugs
    assert "evasion-budget" in slugs


def test_incident_withholds_ground_truth_on_the_wire(client):
    r = client.post(
        "/api/twins/incident-diagnosis/run",
        json={"inputs": {"scenario": "query_flood", "commit_diagnosis": False}},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["evidence_type"] == "SIMULATED_RESULT"
    assert "ground_truth" not in body["outputs"]
    assert "revealed_attack" not in body["outputs"]
    assert "withheld" not in body


def test_incident_reveals_after_commit(client):
    r = client.post(
        "/api/twins/incident-diagnosis/run",
        json={"inputs": {"scenario": "query_flood", "commit_diagnosis": True, "diagnosis": "extraction"}},
    )
    assert r.json()["outputs"]["match"] == 1
    assert r.json()["outputs"]["revealed_attack"] == "extraction"


def test_concepts_scaled(client):
    body = client.get("/api/concepts").json()
    assert body["total"] >= 100


def test_search_top_level(client):
    r = client.get("/api/search", params={"q": "carlini wagner"})
    assert r.status_code == 200
    assert r.json()["results"]


def test_spans_lookup(client):
    hits = client.get("/api/search", params={"q": "hopskipjump"}).json()["results"]
    span_id = hits[0]["span_id"]
    r = client.get(f"/api/spans/{span_id}")
    assert r.status_code == 200
    assert r.json()["id"] == span_id


def test_lessons_and_learning_aliases(client):
    lessons = client.get("/api/lessons").json()["lessons"]
    assert lessons
    one = client.get(f"/api/lessons/{lessons[0]['slug']}")
    assert one.status_code == 200
    due = client.get("/api/learning/reviews/due")
    assert due.status_code == 200


def test_tutor_session_and_sse(client):
    s = client.post("/api/tutor/sessions", json={"mode": "course", "title": "test"}).json()
    r = client.post(
        f"/api/tutor/sessions/{s['id']}/messages",
        json={"content": "Explain Carlini and Wagner", "mode": "course", "provider": "demo"},
    )
    assert r.status_code == 200
    assert "data:" in r.text


def test_notebook_insights_tabs(client):
    nbs = client.get("/api/notebooks").json()["notebooks"]
    flag = next(n for n in nbs if n["filename"] == "1_evasion-open-box.ipynb")
    detail = client.get(f"/api/notebooks/{flag['id']}").json()
    code = next(c for c in detail["cells"] if c["cell_type"] == "code")
    for k in ("plain", "why", "business", "should", "verify", "failure"):
        assert code["insights"][k]
