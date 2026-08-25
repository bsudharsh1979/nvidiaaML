"""Simulation boundary tests (spec §78): never NaN/Inf/negative/impossible."""
from __future__ import annotations

import math

import pytest

from app.twins.engine import available_twins, simulate, sweep


def _sane(v):
    if isinstance(v, bool):
        return True
    if isinstance(v, (int, float)):
        return math.isfinite(v) and v >= 0
    return True


BOUNDARY_INPUTS = {
    "evasion-budget": [
        {"attack": "cw", "epsilon": 0.0, "model_robustness": 0.0},
        {"attack": "hopskipjump", "epsilon": 1.0, "query_limit": 0, "model_robustness": 1.0},
        {"attack": "simba", "epsilon": 0.0, "query_limit": 50000, "targeted": True},
    ],
    "extraction-budget": [
        {"query_budget": 1, "query_strategy": "random", "surrogate_capacity": 0.1},
        {"query_budget": 200000, "query_strategy": "boundary", "surrogate_capacity": 1.5},
    ],
    "membership-inference": [
        {"generalization_gap": 0.0, "shadow_models": 0, "dp_epsilon": 0.1},
        {"generalization_gap": 0.6, "shadow_models": 32, "dp_epsilon": 100.0},
    ],
    "inversion-lab": [
        {"iterations": 0, "class_variability": 1.0, "prior_strength": 0.0},
        {"iterations": 5000, "class_variability": 0.0, "prior_strength": 1.0},
    ],
    "poisoning-lab": [
        {"poison_rate": 0.0, "clean_label": True, "use_trigger": False, "defense": "spectral"},
        {"poison_rate": 0.5, "clean_label": False, "use_trigger": True, "defense": "none"},
    ],
    "prompt-injection": [
        {"injection_type": "indirect", "attacker_skill": 0.0, "system_prompt_hardening": True,
         "input_filtering": True, "privilege_separation": True},
        {"injection_type": "direct", "attacker_skill": 1.0},
    ],
    "llm-extraction": [
        {"model_size_b": 0.1, "duplication": 1, "samples": 10, "temperature": 0.0},
        {"model_size_b": 175.0, "duplication": 1000, "samples": 100000, "temperature": 1.5},
    ],
    "attack-optimization": [
        {"trials": 1, "search_dims": 8, "sampler": "random", "noise": 0.5},
        {"trials": 500, "search_dims": 1, "sampler": "tpe", "noise": 0.0},
    ],
    "defense-lab": [
        {"defense": "distillation", "strength": 0.8, "eval_attack": "fgsm"},
        {"defense": "distillation", "strength": 0.8, "eval_attack": "hopskipjump"},
        {"defense": "none", "strength": 0.0, "eval_attack": "cw"},
    ],
}


@pytest.mark.parametrize("slug", list(BOUNDARY_INPUTS.keys()))
def test_boundary_outputs_are_sane(slug):
    for inp in BOUNDARY_INPUTS[slug]:
        res = simulate(slug, inp)
        for k, v in res.outputs.items():
            assert _sane(v), f"{slug}.{k} produced insane value {v} for {inp}"


def test_rates_never_exceed_one():
    res = simulate("evasion-budget", {"attack": "cw", "epsilon": 1.0, "model_robustness": 0.0})
    assert 0.0 <= res.outputs["attack_success_rate"] <= 1.0


def test_zero_queries_for_open_box():
    res = simulate("evasion-budget", {"attack": "cw", "epsilon": 0.2})
    assert res.outputs["queries_used"] == 0


def test_closed_box_spends_queries():
    res = simulate("evasion-budget", {"attack": "hopskipjump", "epsilon": 0.2, "query_limit": 10000})
    assert res.outputs["queries_used"] > 0


def test_distillation_flagged_as_gradient_masking():
    # Distillation looks robust vs FGSM but collapses vs gradient-free -> masking flag set.
    res = simulate("defense-lab", {"defense": "distillation", "strength": 0.8, "eval_attack": "hopskipjump"})
    assert res.outputs["gradient_masking"] == 1


def test_sweep_series_are_finite():
    s = sweep("membership-inference", "generalization_gap", [0.0, 0.2, 0.4, 0.6], {})
    for name, vals in s["series"].items():
        assert all(math.isfinite(v) for v in vals), name
