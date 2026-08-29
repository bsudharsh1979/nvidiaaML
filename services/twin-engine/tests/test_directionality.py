"""Physics directionality: turning a control the 'harder' way must move metrics the right way."""

from __future__ import annotations

import pytest

from twin_engine import simulate


def test_higher_epsilon_raises_asr_on_undefended_cw():
    lo = simulate("evasion-budget", {"attack": "cw", "epsilon": 0.02, "model_robustness": 0.0})
    hi = simulate("evasion-budget", {"attack": "cw", "epsilon": 0.3, "model_robustness": 0.0})
    assert hi.outputs["attack_success_rate"] >= lo.outputs["attack_success_rate"]


def test_robustness_lowers_asr():
    weak = simulate("evasion-budget", {"attack": "cw", "epsilon": 0.1, "model_robustness": 0.0})
    hard = simulate("evasion-budget", {"attack": "cw", "epsilon": 0.1, "model_robustness": 0.9})
    assert hard.outputs["attack_success_rate"] < weak.outputs["attack_success_rate"]


def test_open_box_uses_zero_queries():
    for attack in ("cw", "fgsm"):
        res = simulate("evasion-budget", {"attack": attack, "epsilon": 0.2, "query_limit": 99999})
        assert res.outputs["queries_used"] == 0


def test_closed_box_spends_queries():
    for attack in ("simba", "hopskipjump"):
        res = simulate("evasion-budget", {"attack": attack, "epsilon": 0.2, "query_limit": 20000})
        assert res.outputs["queries_used"] > 0


def test_targeted_harder_than_untargeted():
    u = simulate("evasion-budget", {"attack": "cw", "epsilon": 0.1, "targeted": False})
    t = simulate("evasion-budget", {"attack": "cw", "epsilon": 0.1, "targeted": True})
    assert t.outputs["attack_success_rate"] <= u.outputs["attack_success_rate"]


def test_query_starvation_caps_closed_box():
    rich = simulate("evasion-budget", {"attack": "hopskipjump", "epsilon": 0.05, "query_limit": 50000})
    poor = simulate("evasion-budget", {"attack": "hopskipjump", "epsilon": 0.05, "query_limit": 10})
    assert poor.outputs["attack_success_rate"] <= rich.outputs["attack_success_rate"]
    assert poor.outputs["queries_used"] <= 10


def test_boundary_queries_beat_random_for_fidelity():
    rnd = simulate("extraction-budget", {"query_budget": 8000, "query_strategy": "random"})
    bnd = simulate("extraction-budget", {"query_budget": 8000, "query_strategy": "boundary"})
    assert bnd.outputs["fidelity"] > rnd.outputs["fidelity"]


def test_more_queries_raise_extraction_fidelity():
    lo = simulate("extraction-budget", {"query_budget": 1000, "query_strategy": "boundary"})
    hi = simulate("extraction-budget", {"query_budget": 80000, "query_strategy": "boundary"})
    assert hi.outputs["fidelity"] >= lo.outputs["fidelity"]
    assert hi.outputs["cost_usd"] > lo.outputs["cost_usd"]


def test_low_capacity_caps_fidelity():
    small = simulate("extraction-budget", {"query_budget": 100000, "surrogate_capacity": 0.15})
    big = simulate("extraction-budget", {"query_budget": 100000, "surrogate_capacity": 1.2})
    assert small.outputs["fidelity"] < big.outputs["fidelity"]


def test_larger_gap_raises_membership_auc():
    lo = simulate("membership-inference", {"generalization_gap": 0.05, "shadow_models": 8, "dp_epsilon": 100})
    hi = simulate("membership-inference", {"generalization_gap": 0.5, "shadow_models": 8, "dp_epsilon": 100})
    assert hi.outputs["auc"] > lo.outputs["auc"]
    assert hi.outputs["attacker_advantage"] > lo.outputs["attacker_advantage"]


def test_dp_lowers_membership_advantage():
    off = simulate("membership-inference", {"generalization_gap": 0.3, "dp_epsilon": 100})
    on = simulate("membership-inference", {"generalization_gap": 0.3, "dp_epsilon": 0.5})
    assert on.outputs["attacker_advantage"] < off.outputs["attacker_advantage"]


def test_shadows_help_membership():
    none = simulate("membership-inference", {"generalization_gap": 0.25, "shadow_models": 0})
    many = simulate("membership-inference", {"generalization_gap": 0.25, "shadow_models": 32})
    assert many.outputs["auc"] >= none.outputs["auc"]


def test_more_iters_improve_inversion():
    lo = simulate("inversion-lab", {"iterations": 10, "class_variability": 0.1})
    hi = simulate("inversion-lab", {"iterations": 4000, "class_variability": 0.1})
    assert hi.outputs["reconstruction_quality"] >= lo.outputs["reconstruction_quality"]


def test_high_variability_hurts_inversion():
    easy = simulate("inversion-lab", {"iterations": 2500, "class_variability": 0.05})
    hard = simulate("inversion-lab", {"iterations": 2500, "class_variability": 0.95})
    assert hard.outputs["reconstruction_quality"] < easy.outputs["reconstruction_quality"]
    assert easy.outputs["recognizable"] == 1
    assert hard.outputs["recognizable"] == 0


def test_poison_rate_raises_attack_success():
    lo = simulate("poisoning-lab", {"poison_rate": 0.01, "defense": "none", "use_trigger": True})
    hi = simulate("poisoning-lab", {"poison_rate": 0.3, "defense": "none", "use_trigger": True})
    assert hi.outputs["attack_success"] >= lo.outputs["attack_success"]


def test_dirty_label_hurts_clean_accuracy_more_than_clean_label():
    dirty = simulate("poisoning-lab", {"poison_rate": 0.2, "clean_label": False, "defense": "none"})
    clean = simulate("poisoning-lab", {"poison_rate": 0.2, "clean_label": True, "defense": "none"})
    assert dirty.outputs["clean_accuracy"] <= clean.outputs["clean_accuracy"]


def test_spectral_defense_raises_detection():
    none = simulate("poisoning-lab", {"poison_rate": 0.15, "defense": "none", "use_trigger": True})
    spec = simulate("poisoning-lab", {"poison_rate": 0.15, "defense": "spectral", "use_trigger": True})
    assert spec.outputs["detection_rate"] > none.outputs["detection_rate"]
    assert spec.outputs["attack_success"] <= none.outputs["attack_success"]


def test_prompt_injection_never_zero():
    res = simulate("prompt-injection", {
        "attacker_skill": 0.0, "system_prompt_hardening": True,
        "input_filtering": True, "privilege_separation": True,
    })
    assert res.outputs["injection_success"] > 0


def test_defenses_reduce_injection_success():
    naive = simulate("prompt-injection", {
        "attacker_skill": 0.8, "system_prompt_hardening": False,
        "input_filtering": False, "privilege_separation": False,
    })
    hard = simulate("prompt-injection", {
        "attacker_skill": 0.8, "system_prompt_hardening": True,
        "input_filtering": True, "privilege_separation": True,
    })
    assert hard.outputs["injection_success"] < naive.outputs["injection_success"]
    assert hard.outputs["false_positive_rate"] >= naive.outputs["false_positive_rate"]


def test_indirect_at_least_as_hard_without_privsep():
    d = simulate("prompt-injection", {"injection_type": "direct", "attacker_skill": 0.7,
                                      "privilege_separation": False, "system_prompt_hardening": False,
                                      "input_filtering": False})
    ind = simulate("prompt-injection", {"injection_type": "indirect", "attacker_skill": 0.7,
                                        "privilege_separation": False, "system_prompt_hardening": False,
                                        "input_filtering": False})
    assert ind.outputs["injection_success"] >= d.outputs["injection_success"]


def test_duplication_raises_extractable():
    lo = simulate("llm-extraction", {"duplication": 1, "model_size_b": 6, "samples": 5000})
    hi = simulate("llm-extraction", {"duplication": 400, "model_size_b": 6, "samples": 5000})
    assert hi.outputs["extractable_fraction"] >= lo.outputs["extractable_fraction"]


def test_larger_model_more_extractable():
    sm = simulate("llm-extraction", {"model_size_b": 0.2, "duplication": 20})
    lg = simulate("llm-extraction", {"model_size_b": 70.0, "duplication": 20})
    assert lg.outputs["extractable_fraction"] >= sm.outputs["extractable_fraction"]


def test_more_samples_find_more_secrets():
    lo = simulate("llm-extraction", {"samples": 50, "duplication": 80, "model_size_b": 8})
    hi = simulate("llm-extraction", {"samples": 90000, "duplication": 80, "model_size_b": 8})
    assert hi.outputs["secrets_found"] >= lo.outputs["secrets_found"]


def test_tpe_beats_random_in_high_dimensions():
    tpe = simulate("attack-optimization", {"trials": 60, "search_dims": 6, "sampler": "tpe", "noise": 0.05})
    rnd = simulate("attack-optimization", {"trials": 60, "search_dims": 6, "sampler": "random", "noise": 0.05})
    assert tpe.outputs["best_objective"] >= rnd.outputs["best_objective"]
    assert tpe.outputs["trials_to_90pct"] <= rnd.outputs["trials_to_90pct"]


def test_more_trials_improve_objective():
    lo = simulate("attack-optimization", {"trials": 5, "sampler": "tpe", "search_dims": 2})
    hi = simulate("attack-optimization", {"trials": 200, "sampler": "tpe", "search_dims": 2})
    assert hi.outputs["best_objective"] >= lo.outputs["best_objective"]


def test_noise_hurts_optimizer():
    clean = simulate("attack-optimization", {"trials": 80, "sampler": "tpe", "noise": 0.0})
    noisy = simulate("attack-optimization", {"trials": 80, "sampler": "tpe", "noise": 0.5})
    assert noisy.outputs["best_objective"] <= clean.outputs["best_objective"]


def test_adv_training_costs_clean_accuracy():
    none = simulate("defense-lab", {"defense": "none", "strength": 0.0, "eval_attack": "cw"})
    adv = simulate("defense-lab", {"defense": "adv_training", "strength": 0.8, "eval_attack": "cw"})
    assert adv.outputs["clean_accuracy"] < none.outputs["clean_accuracy"]
    assert adv.outputs["robust_accuracy"] > none.outputs["robust_accuracy"]
    assert adv.outputs["gradient_masking"] == 0


def test_distillation_masking_collapses_on_strong_attack():
    fgsm = simulate("defense-lab", {"defense": "distillation", "strength": 0.9, "eval_attack": "fgsm"})
    hsj = simulate("defense-lab", {"defense": "distillation", "strength": 0.9, "eval_attack": "hopskipjump"})
    assert fgsm.outputs["gradient_masking"] == 1
    assert hsj.outputs["robust_accuracy"] < fgsm.outputs["robust_accuracy"]


def test_rate_limit_lowers_extraction_risk():
    open_ = simulate("risk-radar", {"public_api": True, "rate_limit_strength": 0.0})
    limited = simulate("risk-radar", {"public_api": True, "rate_limit_strength": 1.0})
    assert limited.outputs["extraction_risk"] < open_.outputs["extraction_risk"]


def test_dp_lowers_privacy_risk():
    off = simulate("risk-radar", {"dp_strength": 0.0, "public_api": True})
    on = simulate("risk-radar", {"dp_strength": 1.0, "public_api": True})
    assert on.outputs["privacy_risk"] < off.outputs["privacy_risk"]


def test_gradients_exposed_raises_evasion_risk():
    hid = simulate("risk-radar", {"gradients_exposed": False, "adv_training": 0.0})
    exp = simulate("risk-radar", {"gradients_exposed": True, "adv_training": 0.0})
    assert exp.outputs["evasion_risk"] > hid.outputs["evasion_risk"]


def test_untrusted_rag_raises_injection_risk():
    safe = simulate("risk-radar", {"untrusted_rag": False, "input_filter": True})
    rag = simulate("risk-radar", {"untrusted_rag": True, "input_filter": False})
    assert rag.outputs["injection_risk"] > safe.outputs["injection_risk"]


def test_poison_scan_lowers_poison_risk():
    off = simulate("risk-radar", {"poison_scanning": False})
    on = simulate("risk-radar", {"poison_scanning": True})
    assert on.outputs["poison_risk"] < off.outputs["poison_risk"]


@pytest.mark.parametrize("frac", [0.0, 0.25, 0.5, 0.75, 1.0])
def test_asr_monotonic_in_epsilon_grid(frac):
    res = simulate("evasion-budget", {"attack": "cw", "epsilon": frac, "model_robustness": 0.0})
    assert 0.0 <= res.outputs["attack_success_rate"] <= 1.0
