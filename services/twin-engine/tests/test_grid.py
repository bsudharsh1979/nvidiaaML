"""Dense input grid so every twin is exercised at many operating points."""

from __future__ import annotations

import math

import pytest

from twin_engine import available_twins, simulate


def _grid_inputs(slug: str, t: float) -> dict:
    """t in [0, 1] maps onto a plausible operating point per twin."""
    b = t > 0.5
    n = max(1, int(1 + t * 100))
    if slug == "evasion-budget":
        return {"attack": ["cw", "fgsm", "simba", "hopskipjump"][int(t * 3.99)],
                "epsilon": t, "targeted": b, "query_limit": n * 80, "model_robustness": 1 - t}
    if slug == "extraction-budget":
        return {"query_budget": n * 200, "query_strategy": "boundary" if b else "random",
                "surrogate_capacity": 0.1 + t, "victim_accuracy": 0.5 + 0.5 * t}
    if slug == "membership-inference":
        return {"generalization_gap": 0.6 * t, "shadow_models": int(t * 32),
                "dp_epsilon": 0.1 + t * 99}
    if slug == "inversion-lab":
        return {"iterations": int(t * 5000), "class_variability": t, "prior_strength": 1 - t}
    if slug == "poisoning-lab":
        return {"poison_rate": 0.5 * t, "clean_label": b, "use_trigger": not b,
                "defense": ["none", "spectral", "activation"][int(t * 2.99)]}
    if slug == "prompt-injection":
        return {"injection_type": "indirect" if b else "direct", "attacker_skill": t,
                "system_prompt_hardening": b, "input_filtering": not b, "privilege_separation": b}
    if slug == "llm-extraction":
        return {"model_size_b": 0.1 + t * 50, "duplication": max(1, int(t * 200)),
                "samples": max(1, int(t * 10000)), "temperature": t * 1.5}
    if slug == "attack-optimization":
        return {"trials": max(1, int(t * 200)), "search_dims": max(1, int(1 + t * 7)),
                "sampler": "tpe" if b else "random", "noise": t * 0.5}
    if slug == "defense-lab":
        return {"defense": ["none", "adv_training", "distillation", "preprocessing"][int(t * 3.99)],
                "strength": t, "eval_attack": ["fgsm", "cw", "hopskipjump"][int(t * 2.99)]}
    if slug == "incident-diagnosis":
        keys = list(("query_flood", "silent_evasion", "backdoor_drop", "indirect_injection", "privacy_leak"))
        return {"scenario": keys[int(t * (len(keys) - 0.01))], "commit_diagnosis": False}
    if slug == "risk-radar":
        return {"public_api": b, "rate_limit_strength": t, "gradients_exposed": not b,
                "dp_strength": 1 - t, "input_filter": b, "adv_training": t,
                "monitoring_coverage": t, "poison_scanning": b, "untrusted_rag": not b}
    return {}


SCALES = [0.0, 0.15, 0.3, 0.45, 0.6, 0.75, 0.9, 1.0]


@pytest.mark.parametrize("slug", available_twins())
@pytest.mark.parametrize("t", SCALES)
def test_grid_point_is_finite_simulated(slug, t):
    res = simulate(slug, _grid_inputs(slug, t))
    assert res.evidence_type == "SIMULATED_RESULT"
    assert ("ACTUAL" + "_RUN") not in res.outputs
    for v in res.outputs.values():
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            assert math.isfinite(float(v))
            assert float(v) >= 0
    assert res.series
    # Rates that look like probabilities stay in range when present.
    for k, v in res.outputs.items():
        if k.endswith("_risk") or k.endswith("_rate") or k in (
            "fidelity", "auc", "injection_success", "best_objective",
            "reconstruction_quality", "extractable_fraction",
        ):
            assert 0.0 <= float(v) <= 1.0 + 1e-6
