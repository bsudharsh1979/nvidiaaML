"""Walkthrough lecture: order, coverage, compression, glossary, jargon, depth parity."""

from __future__ import annotations

from app.walkthrough.builder import structure_signature
from app.walkthrough.frames import FLAGSHIP, frame_for
from app.walkthrough.speech import (
    STAGE_CHAR_LIMIT,
    GLOSSARY,
    compress_stage,
    humanize_title,
    prepare_narration,
    simple_jargon_hits,
    speak_symbols,
)


def test_humanize_strips_numbering():
    assert humanize_title("2.3.4.1 HopSkipJump") == "HopSkipJump"
    assert humanize_title("## Learning Objectives:") == "Learning Objectives"


def test_speak_symbols_natural():
    assert "then" in speak_symbols("A → B")
    assert "of" in speak_symbols("3/4 of the budget") or "3 of 4" in speak_symbols("3/4")
    assert "equals" in speak_symbols("x = 1")
    assert "?." not in speak_symbols("What now?.")


def test_compress_stage_bound():
    text = "Sentence. " * 80
    out = compress_stage(text, STAGE_CHAR_LIMIT)
    assert len(out) <= STAGE_CHAR_LIMIT


def test_glossary_once_only_and_lowercase():
    text = "the replica talks to another replica and Replica is a brand."
    out, seen, _taught = prepare_narration(text, depth="simple")
    assert "replica" in seen
    assert out.count("(another running copy of the model server)") == 1
    assert "Replica (" not in out


def test_glossary_skips_existing_parens():
    text = "the replica (already defined) is here and later replica appears"
    out, seen, _taught = prepare_narration(text, depth="simple")
    assert "(already defined)" in out


def test_simple_mode_blocks_jargon():
    raw = "The Monte-Carlo estimate of the Kerckhoffs assumption."
    out, _, _ = prepare_narration(raw, depth="simple")
    assert simple_jargon_hits(out) == []


def _all_notebooks(client):
    return client.get("/api/notebooks").json()["notebooks"]


def test_every_notebook_has_simple_and_expert_frames(client):
    nbs = _all_notebooks(client)
    assert nbs
    for nb in nbs:
        fr = frame_for(nb["filename"])
        assert fr["simple_model"].strip()
        assert fr["expert_model"].strip()
        assert fr["big_idea_hook"].strip()
        assert fr["game_plan"].strip()
        assert fr["one_thing"].strip()


def test_flagship_has_stage_crux():
    with_crux = [name for name, fr in FLAGSHIP.items() if fr["stage_crux"]]
    assert "1_evasion-open-box.ipynb" in with_crux
    assert len(with_crux) >= 6


def test_walkthrough_default_is_simple(client):
    nbs = _all_notebooks(client)
    flag = next(n for n in nbs if n["filename"] == "1_evasion-open-box.ipynb")
    r = client.get(f"/api/notebooks/{flag['id']}/walkthrough")
    assert r.status_code == 200
    body = r.json()
    assert body["depth"] == "simple"
    kinds = [s["kind"] for s in body["steps"]]
    assert kinds[0] == "big_idea"
    assert "the_model" in kinds
    assert "game_plan" in kinds
    assert kinds[-1] == "one_thing"
    assert "stage" in kinds


def test_walkthrough_structure_parity_and_range_coverage(client):
    nbs = _all_notebooks(client)
    for nb in nbs:
        simple = client.get(f"/api/notebooks/{nb['id']}/walkthrough", params={"depth": "simple"}).json()
        expert = client.get(f"/api/notebooks/{nb['id']}/walkthrough", params={"depth": "expert"}).json()
        assert structure_signature(simple) == structure_signature(expert)
        detail = client.get(f"/api/notebooks/{nb['id']}").json()
        n_cells = detail["cell_count"]
        covered = set()
        for s in simple["steps"]:
            if s["kind"] == "stage":
                assert s["cell_start"] is not None and s["cell_end"] is not None
                for i in range(s["cell_start"], s["cell_end"] + 1):
                    covered.add(i)
                raw = s["narration"]
                # after glossary may exceed 620 slightly; still bound
                assert len(raw) < 900, f"{nb['filename']} stage too long: {len(raw)}"
        if n_cells:
            assert min(covered) == 0
            assert max(covered) == n_cells - 1
        # jargon
        blob = " ".join(s["narration"] for s in simple["steps"])
        assert simple_jargon_hits(blob) == []
        # glossary once
        for term, gloss in GLOSSARY.items():
            assert blob.count(f"{term} ({gloss})") <= 1


def test_walkthrough_by_filename(client):
    r = client.get("/api/notebooks/1_evasion-open-box.ipynb/walkthrough")
    assert r.status_code == 200
    assert r.json()["filename"] == "1_evasion-open-box.ipynb"


def test_unknown_notebook_explains_staleness(client):
    r = client.get("/api/notebooks/99999")
    assert r.status_code == 404
    assert "stale" in r.json()["detail"].lower() or "deterministic" in r.json()["detail"].lower()
