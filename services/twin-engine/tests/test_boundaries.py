"""Boundary / NaN / clamp / sweep coverage across every twin."""

from __future__ import annotations

import math

import pytest

from twin_engine import available_twins, simulate, sweep
from twin_engine.core import clamp, finite


BOUNDARY = {
    "evasion-budget": [
        {"attack": "cw", "epsilon": 0.0, "model_robustness": 0.0},
        {"attack": "hopskipjump", "epsilon": 1.0, "query_limit": 0, "model_robustness": 1.0},
        {"attack": "simba", "epsilon": 0.0, "query_limit": 50000, "targeted": True},
        {"attack": "fgsm", "epsilon": 1.0, "targeted": True, "model_robustness": 1.0},
    ],
    "extraction-budget": [
        {"query_budget": 1, "query_strategy": "random", "surrogate_capacity": 0.1},
        {"query_budget": 200000, "query_strategy": "boundary", "surrogate_capacity": 1.5},
        {"query_budget": 50, "query_strategy": "boundary", "victim_accuracy": 0.5},
        {"query_budget": 5000, "query_strategy": "random", "victim_accuracy": 1.0},
    ],
    "membership-inference": [
        {"generalization_gap": 0.0, "shadow_models": 0, "dp_epsilon": 0.1},
        {"generalization_gap": 0.6, "shadow_models": 32, "dp_epsilon": 100.0},
        {"generalization_gap": 0.3, "shadow_models": 1, "dp_epsilon": 2.0},
        {"generalization_gap": 0.01, "shadow_models": 8, "dp_epsilon": 0.5},
    ],
    "inversion-lab": [
        {"iterations": 0, "class_variability": 1.0, "prior_strength": 0.0},
        {"iterations": 5000, "class_variability": 0.0, "prior_strength": 1.0},
        {"iterations": 100, "class_variability": 0.5, "prior_strength": 0.5},
        {"iterations": 800, "class_variability": 0.8, "prior_strength": 0.2},
    ],
    "poisoning-lab": [
        {"poison_rate": 0.0, "clean_label": True, "use_trigger": False, "defense": "spectral"},
        {"poison_rate": 0.5, "clean_label": False, "use_trigger": True, "defense": "none"},
        {"poison_rate": 0.1, "clean_label": True, "use_trigger": True, "defense": "activation"},
        {"poison_rate": 0.25, "clean_label": False, "use_trigger": False, "defense": "spectral"},
    ],
    "prompt-injection": [
        {"injection_type": "indirect", "attacker_skill": 0.0, "system_prompt_hardening": True,
         "input_filtering": True, "privilege_separation": True},
        {"injection_type": "direct", "attacker_skill": 1.0,
         "system_prompt_hardening": False, "input_filtering": False, "privilege_separation": False},
        {"injection_type": "indirect", "attacker_skill": 0.5, "privilege_separation": True},
        {"injection_type": "direct", "attacker_skill": 0.3, "input_filtering": True},
    ],
    "llm-extraction": [
        {"model_size_b": 0.1, "duplication": 1, "samples": 10, "temperature": 0.0},
        {"model_size_b": 175.0, "duplication": 1000, "samples": 100000, "temperature": 1.5},
        {"model_size_b": 1.5, "duplication": 5, "samples": 200, "temperature": 0.4},
        {"model_size_b": 13.0, "duplication": 50, "samples": 8000, "temperature": 1.2},
    ],
    "attack-optimization": [
        {"trials": 1, "search_dims": 8, "sampler": "random", "noise": 0.5},
        {"trials": 500, "search_dims": 1, "sampler": "tpe", "noise": 0.0},
        {"trials": 25, "search_dims": 4, "sampler": "tpe", "noise": 0.2},
        {"trials": 10, "search_dims": 3, "sampler": "random", "noise": 0.0},
    ],
    "defense-lab": [
        {"defense": "distillation", "strength": 0.8, "eval_attack": "fgsm"},
        {"defense": "distillation", "strength": 0.8, "eval_attack": "hopskipjump"},
        {"defense": "none", "strength": 0.0, "eval_attack": "cw"},
        {"defense": "preprocessing", "strength": 1.0, "eval_attack": "cw"},
        {"defense": "adv_training", "strength": 1.0, "eval_attack": "hopskipjump"},
    ],
    "incident-diagnosis": [
        {"scenario": "query_flood", "commit_diagnosis": False},
        {"scenario": "silent_evasion", "commit_diagnosis": False},
        {"scenario": "backdoor_drop", "commit_diagnosis": True, "diagnosis": "poisoning"},
        {"scenario": "privacy_leak", "commit_diagnosis": True, "diagnosis": "evasion"},
        {"scenario": "indirect_injection", "commit_diagnosis": False},
    ],
    "risk-radar": [
        {"public_api": True, "rate_limit_strength": 0.0, "gradients_exposed": True, "dp_strength": 0.0},
        {"public_api": False, "rate_limit_strength": 1.0, "dp_strength": 1.0, "adv_training": 1.0,
         "monitoring_coverage": 1.0, "poison_scanning": True, "untrusted_rag": False, "input_filter": True},
        {"public_api": True, "untrusted_rag": True, "input_filter": False},
        {"gradients_exposed": False, "adv_training": 0.5, "rate_limit_strength": 0.4},
    ],
}


@pytest.mark.parametrize("slug", list(BOUNDARY))
@pytest.mark.parametrize("idx", range(5))
def test_boundary_outputs_finite(slug, idx):
    cases = BOUNDARY[slug]
    if idx >= len(cases):
        pytest.skip("fewer than 5 cases")
    res = simulate(slug, cases[idx])
    assert res.evidence_type == "SIMULATED_RESULT"
    for k, v in res.outputs.items():
        assert finite(v), f"{slug}.{k}={v}"
        if k.endswith(("_rate", "_risk", "accuracy", "fidelity", "auc", "success")) or k in (
            "attack_success_rate", "injection_success", "false_positive_rate",
            "extractable_fraction", "precision_at_perplexity", "best_objective",
            "reconstruction_quality", "confidence_drop", "detectability",
            "attacker_advantage", "tpr_at_low_fpr", "overall_risk",
        ):
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                assert 0.0 <= float(v) <= 1.0 + 1e-6 or k in ("l2_distortion", "queries_used", "cost_usd",
                                                              "secrets_found", "trials_to_90pct",
                                                              "open_drills", "query_rate_zscore",
                                                              "gradient_calls")


@pytest.mark.parametrize("slug", available_twins())
def test_default_run_has_notes_and_series(slug):
    res = simulate(slug, {})
    assert isinstance(res.notes, list)
    assert len(res.series) == 8
    assert res.series[0]["t"] == 0
    assert "metrics" in res.series[-1]


def test_clamp_nan_inf():
    assert clamp(float("nan")) == 0.0
    assert clamp(float("inf")) == 1.0
    assert clamp(float("-inf")) == 0.0
    assert clamp(2.0) == 1.0
    assert clamp(-1.0) == 0.0
    assert clamp(0.3) == 0.3


@pytest.mark.parametrize("slug,control,values", [
    ("evasion-budget", "epsilon", [0.0, 0.05, 0.2, 0.5, 1.0]),
    ("extraction-budget", "query_budget", [100, 1000, 10000, 50000]),
    ("membership-inference", "generalization_gap", [0.0, 0.2, 0.4, 0.6]),
    ("inversion-lab", "iterations", [0, 200, 1500, 4000]),
    ("poisoning-lab", "poison_rate", [0.0, 0.05, 0.2, 0.4]),
    ("prompt-injection", "attacker_skill", [0.0, 0.3, 0.6, 1.0]),
    ("llm-extraction", "duplication", [1, 10, 100, 500]),
    ("attack-optimization", "trials", [5, 20, 80, 200]),
    ("defense-lab", "strength", [0.0, 0.3, 0.6, 1.0]),
    ("risk-radar", "rate_limit_strength", [0.0, 0.3, 0.6, 1.0]),
])
def test_sweep_finite(slug, control, values):
    s = sweep(slug, control, values, {})
    assert s["evidence_type"] == "SIMULATED_RESULT"
    assert s["x"] == values
    assert s["series"]
    for name, vals in s["series"].items():
        assert len(vals) == len(values)
        assert all(math.isfinite(float(v)) for v in vals), name


def test_unknown_twin_raises():
    with pytest.raises(KeyError):
        simulate("not-a-twin", {})


def test_available_twins_count():
    ids = available_twins()
    assert 8 <= len(ids) <= 12
    assert "incident-diagnosis" in ids
    assert "risk-radar" in ids
    assert "evasion-budget" in ids
