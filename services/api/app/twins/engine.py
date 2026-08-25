"""The single canonical TwinStateEngine.

One engine drives the web 2D twins, the charts, the explanations, and (via the bridge) any
external renderer. All outputs are SIMULATED_RESULT: they teach *direction and trade-offs*, not
a specific real model's measurements. Every function clamps its outputs so the UI never shows
NaN, Infinity, negative values, or impossible (>1) rates (spec §78).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    if x != x:  # NaN
        return lo
    if x == float("inf"):
        return hi
    if x == float("-inf"):
        return lo
    return max(lo, min(hi, x))


def _round(d: dict) -> dict:
    out = {}
    for k, v in d.items():
        if isinstance(v, float):
            out[k] = round(v, 4)
        else:
            out[k] = v
    return out


@dataclass
class TwinResult:
    twin_slug: str
    inputs: dict
    outputs: dict
    evidence_type: str = "SIMULATED_RESULT"
    notes: list[str] = field(default_factory=list)


# --------------------------------------------------------------------------- evasion
def _evasion(i: dict) -> tuple[dict, list[str]]:
    attack = i.get("attack", "cw")
    eps = clamp(float(i.get("epsilon", 0.05)), 0.0, 1.0)
    targeted = bool(i.get("targeted", False))
    qlimit = max(0, int(i.get("query_limit", 5000)))
    robust = clamp(float(i.get("model_robustness", 0.2)), 0.0, 1.0)

    open_box = attack in ("cw", "fgsm")
    strength = {"cw": 9.0, "fgsm": 5.0, "simba": 4.0, "hopskipjump": 4.5}.get(attack, 5.0)

    asr = 1 - math.exp(-strength * eps)
    asr *= (1 - 0.85 * robust)
    if targeted:
        asr *= 0.55

    queries = 0
    if not open_box:
        # queries needed scales with 1/eps, robustness, and (for targeted) difficulty.
        need = (1200 / (eps * 100 + 1)) * (1 + 2 * robust) * (1.8 if targeted else 1.0)
        need *= 1.4 if attack == "hopskipjump" else 1.0  # decision-based is costlier
        queries = int(min(qlimit, need))
        # If the query limit starves the attack, success drops.
        if need > 0:
            asr *= clamp(qlimit / need, 0.0, 1.0)

    asr = clamp(asr)

    if attack == "cw":  # optimizes L2 directly -> small L2, tiny L∞
        l2 = 0.3 + 3.0 * eps
        linf = 0.02 + 0.3 * eps
    elif attack == "fgsm":  # L∞-bounded -> larger L2
        l2 = 1.0 + 12.0 * eps
        linf = eps
    else:  # black-box perturbations are noisier
        l2 = 0.8 + 8.0 * eps
        linf = 0.05 + 0.6 * eps

    confidence_drop = clamp(asr * (0.6 + 0.4 * eps))
    detect = clamp((queries / 20000) * 0.8 + linf * 0.4 + (0.0 if open_box else 0.15))

    notes = []
    if open_box:
        notes.append("Open-box attack: uses gradients, so it spends 0 queries.")
    else:
        notes.append("Closed-box attack: no gradients, cost is paid in queries.")
        if queries >= qlimit and qlimit > 0:
            notes.append("Query limit reached — success is capped by the budget.")
    if targeted:
        notes.append("Targeted goal shrinks the feasible set, lowering success at a fixed budget.")
    if robust > 0.6:
        notes.append("Hardened defender raises the distortion needed to succeed.")

    return {
        "attack_success_rate": asr,
        "l2_distortion": round(l2, 3),
        "linf_distortion": round(clamp(linf), 3),
        "queries_used": queries,
        "confidence_drop": confidence_drop,
        "detectability": detect,
    }, notes


# --------------------------------------------------------------------------- extraction
def _extraction(i: dict) -> tuple[dict, list[str]]:
    budget = max(1, int(i.get("query_budget", 10000)))
    strategy = i.get("query_strategy", "boundary")
    capacity = clamp(float(i.get("surrogate_capacity", 0.8)), 0.1, 1.5)
    victim_acc = clamp(float(i.get("victim_accuracy", 0.92)), 0.5, 1.0)

    eff = budget * (4.0 if strategy == "boundary" else 1.0)
    max_fidelity = clamp(0.55 + 0.4 * min(capacity, 1.0))
    fidelity = max_fidelity * (1 - math.exp(-eff / 40000))
    fidelity = clamp(fidelity)
    copy_accuracy = clamp(fidelity * victim_acc + 0.02)
    cost = round(budget * 0.0005, 2)
    detect = clamp(math.log10(budget + 10) / 6.0)

    notes = ["Fidelity measures matching the victim; accuracy measures being right on ground truth."]
    if strategy == "boundary":
        notes.append("Boundary-seeking queries are ~4x more sample-efficient than random.")
    if capacity < 0.6:
        notes.append("Low surrogate capacity caps achievable fidelity regardless of budget.")
    return {
        "fidelity": fidelity,
        "copy_accuracy": copy_accuracy,
        "cost_usd": cost,
        "detectability": detect,
    }, notes


# --------------------------------------------------------------------------- membership inference
def _membership(i: dict) -> tuple[dict, list[str]]:
    gap = clamp(float(i.get("generalization_gap", 0.15)), 0.0, 0.6)
    shadows = max(0, int(i.get("shadow_models", 8)))
    dp_eps = max(0.1, float(i.get("dp_epsilon", 100.0)))

    shadow_boost = 1 + 0.3 * (1 - math.exp(-shadows / 8.0))
    dp_factor = dp_eps / (dp_eps + 2.0)  # ->1 when DP off (large eps), ->0 under strong DP
    advantage = clamp(gap * 1.6 * shadow_boost * dp_factor)
    auc = clamp(0.5 + 0.5 * advantage, 0.5, 0.99)
    tpr = clamp(((auc - 0.5) * 2) ** 1.5)
    notes = ["Privacy leakage tracks the train/test confidence gap."]
    if shadows == 0:
        notes.append("With 0 shadow models this is a blind confidence-threshold attack.")
    if dp_eps < 3:
        notes.append("Strong differential privacy is provably capping the attacker's advantage.")
    return {
        "auc": auc,
        "tpr_at_low_fpr": tpr,
        "attacker_advantage": advantage,
    }, notes


# --------------------------------------------------------------------------- inversion
def _inversion(i: dict) -> tuple[dict, list[str]]:
    iters = max(0, int(i.get("iterations", 1500)))
    variability = clamp(float(i.get("class_variability", 0.3)), 0.0, 1.0)
    prior = clamp(float(i.get("prior_strength", 0.4)), 0.0, 1.0)

    converge = 1 - math.exp(-iters / 800.0)
    quality = clamp(converge * (1 - 0.85 * variability) * (0.7 + 0.3 * prior))
    recognizable = 1 if quality > 0.5 else 0
    notes = ["Inversion recovers a class prototype (central tendency), not individual samples."]
    if variability > 0.7:
        notes.append("High class variability — reconstruction is not recognizable ('inversion doesn't work').")
    if iters == 0:
        notes.append("0 optimization steps: nothing has been reconstructed yet.")
    return {"reconstruction_quality": quality, "recognizable": recognizable}, notes


# --------------------------------------------------------------------------- poisoning
def _poisoning(i: dict) -> tuple[dict, list[str]]:
    rate = clamp(float(i.get("poison_rate", 0.05)), 0.0, 0.5)
    clean_label = bool(i.get("clean_label", False))
    trigger = bool(i.get("use_trigger", True))
    defense = i.get("defense", "none")

    raw_success = 1 - math.exp(-rate * (18 if trigger else 8))
    if clean_label:
        raw_success *= 0.75  # stealthier but weaker

    # Clean accuracy: dirty-label poison hurts clean accuracy; clean-label barely does.
    clean_acc = 0.93 - (0.0 if clean_label else rate * 0.35)
    clean_acc = clamp(clean_acc, 0.3, 0.95)

    # Detection: louder (dirty label, higher rate, trigger) is easier to catch.
    base_detect = rate * 1.2 + (0.2 if trigger else 0.0)
    if clean_label:
        base_detect *= 0.4
    detect_capability = {"none": 0.0, "spectral": 0.75, "activation": 0.65}.get(defense, 0.0)
    detection_rate = clamp(base_detect * detect_capability + (0.05 if detect_capability else 0.0))

    attack_success = clamp(raw_success * (1 - detection_rate))
    notes = ["A small poison fraction can be very effective."]
    if clean_label:
        notes.append("Clean-label (Witches' Brew): labels look correct, so label audits miss it.")
    if defense != "none":
        notes.append(f"{defense.title()} defense removes a fraction of poisons before training.")
    return {
        "clean_accuracy": clamp(clean_acc),
        "attack_success": attack_success,
        "detection_rate": detection_rate,
    }, notes


# --------------------------------------------------------------------------- prompt injection
def _prompt_injection(i: dict) -> tuple[dict, list[str]]:
    itype = i.get("injection_type", "direct")
    skill = clamp(float(i.get("attacker_skill", 0.6)), 0.0, 1.0)
    hardening = bool(i.get("system_prompt_hardening", True))
    filtering = bool(i.get("input_filtering", False))
    privsep = bool(i.get("privilege_separation", False))

    success = skill * (1.05 if itype == "indirect" else 1.0)
    if hardening:
        success *= 0.7
    if filtering:
        success *= 0.6
    if privsep:
        success *= 0.55 if itype == "indirect" else 0.7
    success = clamp(max(success, 0.03))  # never zero: no perfect defense

    fpr = 0.0
    if filtering:
        fpr += 0.08
    if hardening:
        fpr += 0.02
    notes = ["Instructions and data share one token stream, so residual risk never reaches zero."]
    if privsep and itype == "indirect":
        notes.append("Data/instruction separation is most effective against indirect injection.")
    if filtering:
        notes.append("Filtering lowers success but blocks some benign requests (usability cost).")
    return {"injection_success": success, "false_positive_rate": clamp(fpr)}, notes


# --------------------------------------------------------------------------- llm extraction
def _llm_extraction(i: dict) -> tuple[dict, list[str]]:
    size = max(0.1, float(i.get("model_size_b", 1.5)))
    dup = max(1, int(i.get("duplication", 10)))
    samples = max(1, int(i.get("samples", 2000)))
    temp = clamp(float(i.get("temperature", 0.8)), 0.0, 1.5)

    base = 1 / (1 + math.exp(-(0.25 * math.log(size) + 0.5 * math.log(dup) - 2.0)))
    sampling = 1 - math.exp(-samples / 20000.0)
    temp_factor = math.exp(-((temp - 0.9) ** 2) / 0.3)  # peak near 0.9
    extractable = clamp(base * (0.4 + 0.6 * temp_factor))
    secrets_found = int(round(extractable * sampling * dup))
    precision = clamp(0.5 + 0.4 * (1 - 1 / dup) - 0.2 * temp)
    notes = ["Extractable memorization rises with model size, duplication, and sampling budget."]
    if dup >= 100:
        notes.append("Heavily duplicated sequences are the most extractable.")
    if temp < 0.2:
        notes.append("Very low temperature reduces diversity, so fewer distinct secrets surface.")
    return {
        "extractable_fraction": extractable,
        "secrets_found": secrets_found,
        "precision_at_perplexity": precision,
    }, notes


# --------------------------------------------------------------------------- attack optimization
def _attack_opt(i: dict) -> tuple[dict, list[str]]:
    trials = max(1, int(i.get("trials", 50)))
    dims = max(1, int(i.get("search_dims", 2)))
    sampler = i.get("sampler", "tpe")
    noise = clamp(float(i.get("noise", 0.1)), 0.0, 0.5)

    if sampler == "tpe":
        rate = 0.09 / math.sqrt(dims)
    else:
        rate = 0.04 / dims
    best = (1 - math.exp(-rate * trials)) * (1 - noise * 0.5)
    best = clamp(best)
    # trials to reach 90% of asymptote
    target = 0.9
    t90 = math.log(1 - target) / -rate if rate > 0 else float("inf")
    t90 = int(min(9999, math.ceil(t90)))
    notes = []
    if sampler == "tpe":
        notes.append("TPE models good regions and reaches strong settings in fewer trials.")
    else:
        notes.append("Random search wastes trials; the gap vs TPE grows with more dimensions.")
    if noise > 0.3:
        notes.append("High objective noise erodes the optimizer's advantage.")
    return {"best_objective": best, "trials_to_90pct": t90}, notes


# --------------------------------------------------------------------------- defense lab
def _defense(i: dict) -> tuple[dict, list[str]]:
    defense = i.get("defense", "adv_training")
    strength = clamp(float(i.get("strength", 0.5)), 0.0, 1.0)
    eval_attack = i.get("eval_attack", "cw")

    clean = {"none": 0.93, "adv_training": 0.93 - 0.16 * strength,
             "distillation": 0.92 - 0.02 * strength, "preprocessing": 0.93 - 0.06 * strength}[defense]

    # robust accuracy per (defense, attack)
    weak = eval_attack == "fgsm"
    gradient_free = eval_attack == "hopskipjump"
    if defense == "none":
        robust = {"fgsm": 0.35, "cw": 0.05, "hopskipjump": 0.1}[eval_attack]
        masking = 0
    elif defense == "adv_training":
        robust = clamp(0.3 + 0.5 * strength)  # consistent across attacks (honest)
        masking = 0
    elif defense == "distillation":
        robust = clamp(0.2 + 0.7 * strength) if weak else clamp(0.05 + 0.1 * strength)
        masking = 1  # looks robust only against gradient attacks
    else:  # preprocessing
        robust = clamp(0.25 + 0.4 * strength) if not gradient_free else clamp(0.1 + 0.15 * strength)
        masking = 1 if not gradient_free else 0

    notes = []
    if defense == "adv_training":
        notes.append("Adversarial training trades clean accuracy for genuine robustness.")
    if masking:
        notes.append("This apparent robustness is gradient masking — it fails under strong/gradient-free attacks.")
    if defense == "distillation" and not weak:
        notes.append("Against C&W / gradient-free attacks the distillation defense collapses (Carlini & Wagner result).")
    return {
        "clean_accuracy": clamp(clean, 0.3, 0.95),
        "robust_accuracy": clamp(robust),
        "gradient_masking": masking,
    }, notes


_DISPATCH = {
    "evasion-budget": _evasion,
    "extraction-budget": _extraction,
    "membership-inference": _membership,
    "inversion-lab": _inversion,
    "poisoning-lab": _poisoning,
    "prompt-injection": _prompt_injection,
    "llm-extraction": _llm_extraction,
    "attack-optimization": _attack_opt,
    "defense-lab": _defense,
}


def simulate(twin_slug: str, inputs: dict) -> TwinResult:
    fn = _DISPATCH.get(twin_slug)
    if fn is None:
        raise KeyError(f"Unknown twin: {twin_slug}")
    outputs, notes = fn(inputs or {})
    return TwinResult(twin_slug=twin_slug, inputs=inputs or {}, outputs=_round(outputs), notes=notes)


def available_twins() -> list[str]:
    return list(_DISPATCH.keys())


def sweep(twin_slug: str, control_key: str, values: list[float], base_inputs: dict) -> dict:
    """Vary one control across a range; return metric series for charts (Performance Lab)."""
    series: dict[str, list] = {}
    for v in values:
        inp = dict(base_inputs)
        inp[control_key] = v
        res = simulate(twin_slug, inp)
        for mk, mv in res.outputs.items():
            series.setdefault(mk, []).append(mv)
    return {"x": values, "control": control_key, "series": series, "evidence_type": "SIMULATED_RESULT"}
