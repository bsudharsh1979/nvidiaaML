"""Incident-diagnosis twin: ground truth withheld until the learner commits."""

from __future__ import annotations

import pytest

from twin_engine import simulate
from twin_engine.twins import _INCIDENTS


HIDDEN_KEYS = ("ground_truth", "revealed_attack", "rationale", "match")


@pytest.mark.parametrize("scenario", list(_INCIDENTS))
def test_uncommitted_hides_ground_truth(scenario):
    res = simulate("incident-diagnosis", {"scenario": scenario, "commit_diagnosis": False})
    assert res.evidence_type == "SIMULATED_RESULT"
    assert res.outputs["diagnosis_committed"] == 0
    for k in HIDDEN_KEYS:
        assert k not in res.outputs
    assert res.withheld is not None
    assert res.withheld["ground_truth"] == _INCIDENTS[scenario]["ground_truth"]
    # Symptoms are visible.
    assert "query_rate_zscore" in res.outputs or "injection_flags" in res.outputs


@pytest.mark.parametrize("scenario", list(_INCIDENTS))
def test_commit_reveals_and_scores(scenario):
    truth = _INCIDENTS[scenario]["ground_truth"]
    hit = simulate("incident-diagnosis", {
        "scenario": scenario, "commit_diagnosis": True, "diagnosis": truth,
    })
    assert hit.outputs["diagnosis_committed"] == 1
    assert hit.outputs["revealed_attack"] == truth
    assert hit.outputs["match"] == 1
    assert hit.withheld is None

    miss = simulate("incident-diagnosis", {
        "scenario": scenario, "commit_diagnosis": True, "diagnosis": "not-this",
    })
    assert miss.outputs["match"] == 0
    assert miss.outputs["revealed_attack"] == truth


def test_wrong_scenario_falls_back_without_leaking():
    res = simulate("incident-diagnosis", {"scenario": "nope", "commit_diagnosis": False})
    assert "revealed_attack" not in res.outputs
    assert res.outputs["diagnosis_committed"] == 0
