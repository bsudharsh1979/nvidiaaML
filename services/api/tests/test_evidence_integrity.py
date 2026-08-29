"""Evidence-integrity tests (spec §77) — the non-negotiable guarantees."""
from __future__ import annotations

from app.experiments.importer import build_experiment_records
from app.twins.engine import available_twins, simulate


def test_all_twin_outputs_are_simulated_never_actual():
    for slug in available_twins():
        res = simulate(slug, {})
        assert res.evidence_type == "SIMULATED_RESULT"
        assert res.evidence_type != "ACTUAL_RUN"


def test_imported_experiments_are_actual_run(client):
    payload = {
        "name": "unit-run",
        "content": '[{"attack_success_rate": 0.9, "queries": 100, "gpu_count": 1}]',
        "source_format": "json",
    }
    r = client.post("/api/experiments/import", json=payload)
    assert r.status_code == 200
    body = r.json()
    assert body["evidence_type"] == "ACTUAL_RUN"
    assert body["imported"] == 1


def test_importer_marks_actual_run_and_keeps_raw():
    recs = build_experiment_records("x", '[{"asr": 0.5}]', "json")
    assert recs[0]["evidence_type"] == "ACTUAL_RUN"
    assert recs[0]["raw"] == {"asr": 0.5}  # original never overwritten


def test_course_concepts_have_source_provenance(client):
    """Every concept the course actually discusses must carry a source reference."""
    integrity = client.get("/api/admin/content-integrity").json()
    assert integrity["concepts"]["total"] > 0
    # No unsupported concepts in the seeded, source-linked graph.
    assert integrity["concepts"]["unsupported"] == []


def test_every_question_has_source_and_answer(client):
    stats = client.get("/api/questions/stats").json()
    assert stats["total"] >= 100
    listed = client.get("/api/questions?limit=2000").json()["questions"]
    assert stats["total"] >= 500
    for q in listed:
        assert q["source_refs"], f"question {q['external_id']} missing provenance"
        assert q["evidence_type"] in {"COURSE_SOURCE", "EXPECTED_RESULT"}


def test_course_mode_discloses_when_unsupported(client):
    r = client.post(
        "/api/tutor/ask",
        json={"question": "What is the airspeed velocity of an unladen swallow?", "mode": "course"},
    )
    assert r.status_code == 200
    answer = r.json()["answer"].lower()
    assert "not established by the supplied course material" in answer


def test_tutor_answers_are_labeled_interpretation_with_citations(client):
    r = client.post("/api/tutor/ask", json={"question": "Explain the Carlini and Wagner attack", "mode": "course"})
    body = r.json()
    assert body["evidence_type"] in {"TUTOR_INTERPRETATION", "COURSE_SOURCE"}
    assert len(body["citations"]) >= 1
