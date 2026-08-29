"""Suggested-scenario validation: 3–4 per twin, runnable, SIMULATED_RESULT, finite metrics."""

from __future__ import annotations

import math

import pytest

from twin_engine import available_twins, simulate, suggested_scenarios
from twin_engine.catalog import SUGGESTIONS, validate_suggestions


def test_validate_suggestions_helper_is_clean():
    assert validate_suggestions() == []


@pytest.mark.parametrize("slug", available_twins())
def test_three_or_four_suggestions(slug):
    scenes = suggested_scenarios(slug)
    assert 3 <= len(scenes) <= 4
    names = [s["name"] for s in scenes]
    assert len(names) == len(set(names))


@pytest.mark.parametrize("slug", available_twins())
@pytest.mark.parametrize("idx", range(4))
def test_each_suggestion_runs(slug, idx):
    scenes = SUGGESTIONS[slug]
    if idx >= len(scenes):
        pytest.skip("twin has only 3 suggestions")
    scene = scenes[idx]
    assert scene["name"] and scene["description"] and isinstance(scene["inputs"], dict)
    res = simulate(slug, scene["inputs"])
    assert res.evidence_type == "SIMULATED_RESULT"
    assert res.series and len(res.series) >= 4
    for k, v in res.outputs.items():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            assert math.isfinite(float(v)), f"{slug}.{k}={v}"
            assert float(v) >= 0, f"{slug}.{k}={v}"
