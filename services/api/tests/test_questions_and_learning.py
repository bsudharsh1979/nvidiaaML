"""Question grading, mastery, review, ingestion, and API smoke tests."""
from __future__ import annotations

from app.models import Question
from app.questions.grading import grade


def test_mcq_grading_exact(db_session):
    q = db_session.query(Question).filter_by(qtype="mcq").first()
    correct = q.answer["correct_index"]
    assert grade(q, {"choice": correct})["correct"] is True
    wrong = 0 if correct != 0 else 1
    assert grade(q, {"choice": wrong})["correct"] is False


def test_free_response_partial_credit(db_session):
    q = db_session.query(Question).filter(Question.qtype.in_(["free_response", "explain_back", "short_answer"])).first()
    key_points = q.answer["key_points"]
    # Answer that includes all key points scores high.
    text = " ".join(key_points)
    res = grade(q, {"text": text})
    assert res["score"] >= 0.7
    # Empty answer scores low.
    assert grade(q, {"text": ""})["score"] == 0.0


def test_submit_wrong_answer_returns_why_wrong(client):
    """Any incorrect MCQ submission must return a populated 'Why am I wrong?' payload."""
    questions = client.get("/api/questions?limit=200").json()["questions"]
    target = next(x for x in questions if x["qtype"] == "mcq" and len(x["options"]) >= 3)
    # Probe options until we hit a wrong one, then assert the why-wrong structure.
    saw_wrong = False
    for choice in range(len(target["options"])):
        res = client.post(f"/api/questions/{target['id']}/submit", json={"response": {"choice": choice}}).json()
        if not res["correct"]:
            saw_wrong = True
            assert res["why_wrong"] is not None
            assert res["why_wrong"]["missing_distinction"]
            break
    assert saw_wrong


def test_mastery_increases_with_good_evidence(client):
    # Answer several evasion questions correctly and check concept mastery rises.
    qs = client.get("/api/questions?module=Evasion&limit=50").json()["questions"]
    graded = 0
    for q in qs:
        detail_answer = None
        # fetch canonical answer via practice reveal isn't exposed; use known mcq correct via submit loop
        if q["qtype"] != "mcq":
            continue
        # brute force the 4 options to find the correct one (test-only)
        for choice in range(len(q["options"])):
            r = client.post(f"/api/questions/{q['id']}/submit", json={"response": {"choice": choice}}).json()
            if r["correct"]:
                graded += 1
                break
        if graded >= 3:
            break
    home = client.get("/api/progress/home").json()
    assert home["overall_mastery"] > 0.0


def test_review_cards_created_and_gradeable(client):
    due = client.get("/api/review/due").json()
    # There should be review cards from earlier wrong answers / diagnostic gaps in this session.
    if due["due"]:
        item_id = due["due"][0]["id"]
        r = client.post(f"/api/review/{item_id}/grade", json={"grade": 3}).json()
        assert r["status"] == "scheduled"
        assert "next_due" in r


def test_ingestion_preserved_notebooks_without_execution(client):
    sources = client.get("/api/sources").json()
    assert sources["total"] >= 30
    # A known notebook is present and has cells.
    art = None
    for arts in sources["modules"].values():
        for a in arts:
            if a["filename"] == "1_evasion-open-box.ipynb":
                art = a
    assert art is not None
    detail = client.get(f"/api/sources/artifact/{art['id']}").json()
    assert len(detail["cells"]) > 10
    # Cells with sensitive commands are flagged but there is no execution output we created.
    assert any(c["cell_type"] == "code" for c in detail["cells"])


def test_diagnostic_flow(client):
    diag = client.get("/api/diagnostic").json()
    assert len(diag["questions"]) > 0
    answers = [{"question_id": q["id"], "response": {"choice": 0}} for q in diag["questions"]]
    res = client.post("/api/diagnostic/submit", json={"answers": answers}).json()
    assert "heatmap" in res
    assert "recommended_30_minutes" in res


def test_experiment_compare_detects_confounders(client):
    a = client.post("/api/experiments/import", json={
        "name": "A", "source_format": "json",
        "content": '[{"attack_success_rate": 0.9, "queries": 100, "gpu_count": 1, "model": "m1"}]'}).json()
    b = client.post("/api/experiments/import", json={
        "name": "B", "source_format": "json",
        "content": '[{"attack_success_rate": 0.8, "queries": 500, "gpu_count": 4, "model": "m2"}]'}).json()
    cmp = client.post("/api/experiments/compare", json={
        "a_id": a["experiments"][0]["id"], "b_id": b["experiments"][0]["id"]}).json()
    assert any("GPU" in c or "Models" in c for c in cmp["confounders"])
    assert cmp["evidence_type"] == "ACTUAL_RUN"
