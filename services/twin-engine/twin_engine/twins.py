"""All twin math. Each function returns outputs + notes (+ optional withheld)."""

from __future__ import annotations

import math

from .core import clamp

# --------------------------------------------------------------------------- evasion
def evasion(i: dict) -> tuple[dict, list[str], list[str], list[str]]:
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
        need = (1200 / (eps * 100 + 1)) * (1 + 2 * robust) * (1.8 if targeted else 1.0)
        need *= 1.4 if attack == "hopskipjump" else 1.0
        queries = int(min(qlimit, need))
        if need > 0:
            asr *= clamp(qlimit / need, 0.0, 1.0)

    asr = clamp(asr)

    if attack == "cw":
        l2 = 0.3 + 3.0 * eps
        linf = 0.02 + 0.3 * eps
    elif attack == "fgsm":
        l2 = 1.0 + 12.0 * eps
        linf = eps
    else:
        l2 = 0.8 + 8.0 * eps
        linf = 0.05 + 0.6 * eps

    confidence_drop = clamp(asr * (0.6 + 0.4 * eps))
    detect = clamp((queries / 20000) * 0.8 + linf * 0.4 + (0.0 if open_box else 0.15))

    notes, warnings, teaching = [], [], []
    if open_box:
        notes.append("Open-box attack: uses gradients, so it spends 0 queries.")
        teaching.append("Gradient access buys precision and zero query cost.")
    else:
        notes.append("Closed-box attack: no gradients, cost is paid in queries.")
        teaching.append("Without gradients you probe the decision boundary with queries.")
        if queries >= qlimit and qlimit > 0:
            warnings.append("Query limit reached — success is capped by the budget.")
            notes.append("Query limit reached — success is capped by the budget.")
    if targeted:
        notes.append("Targeted goal shrinks the feasible set, lowering success at a fixed budget.")
    if robust > 0.6:
        warnings.append("Hardened defender raises the distortion needed to succeed.")
        notes.append("Hardened defender raises the distortion needed to succeed.")

    return {
        "attack_success_rate": asr,
        "l2_distortion": round(l2, 3),
        "linf_distortion": round(clamp(linf), 3),
        "queries_used": queries,
        "confidence_drop": confidence_drop,
        "detectability": detect,
    }, notes, warnings, teaching


# --------------------------------------------------------------------------- extraction
def extraction(i: dict) -> tuple[dict, list[str], list[str], list[str]]:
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
    warnings, teaching = [], ["A copy-cat can match the victim and still be wrong on the world."]
    if strategy == "boundary":
        notes.append("Boundary-seeking queries are ~4x more sample-efficient than random.")
        teaching.append("Active queries near the decision boundary teach the surrogate faster.")
    if capacity < 0.6:
        warnings.append("Low surrogate capacity caps achievable fidelity regardless of budget.")
        notes.append("Low surrogate capacity caps achievable fidelity regardless of budget.")
    return {
        "fidelity": fidelity,
        "copy_accuracy": copy_accuracy,
        "cost_usd": cost,
        "detectability": detect,
    }, notes, warnings, teaching


# --------------------------------------------------------------------------- membership inference
def membership(i: dict) -> tuple[dict, list[str], list[str], list[str]]:
    gap = clamp(float(i.get("generalization_gap", 0.15)), 0.0, 0.6)
    shadows = max(0, int(i.get("shadow_models", 8)))
    dp_eps = max(0.1, float(i.get("dp_epsilon", 100.0)))

    shadow_boost = 1 + 0.3 * (1 - math.exp(-shadows / 8.0))
    dp_factor = dp_eps / (dp_eps + 2.0)
    advantage = clamp(gap * 1.6 * shadow_boost * dp_factor)
    auc = clamp(0.5 + 0.5 * advantage, 0.5, 0.99)
    tpr = clamp(((auc - 0.5) * 2) ** 1.5)
    notes = ["Privacy leakage tracks the train/test confidence gap."]
    warnings, teaching = [], ["Overfitting is a privacy bug, not just a generalization bug."]
    if shadows == 0:
        notes.append("With 0 shadow models this is a blind confidence-threshold attack.")
    if dp_eps < 3:
        warnings.append("Strong differential privacy is provably capping the attacker's advantage.")
        notes.append("Strong differential privacy is provably capping the attacker's advantage.")
    return {
        "auc": auc,
        "tpr_at_low_fpr": tpr,
        "attacker_advantage": advantage,
    }, notes, warnings, teaching


# --------------------------------------------------------------------------- inversion
def inversion(i: dict) -> tuple[dict, list[str], list[str], list[str]]:
    iters = max(0, int(i.get("iterations", 1500)))
    variability = clamp(float(i.get("class_variability", 0.3)), 0.0, 1.0)
    prior = clamp(float(i.get("prior_strength", 0.4)), 0.0, 1.0)

    converge = 1 - math.exp(-iters / 800.0)
    quality = clamp(converge * (1 - 0.85 * variability) * (0.7 + 0.3 * prior))
    recognizable = 1 if quality > 0.5 else 0
    notes = ["Inversion recovers a class prototype (central tendency), not individual samples."]
    warnings, teaching = [], ["A blurry 'average face of class 7' is not a stolen training photo."]
    if variability > 0.7:
        warnings.append("High class variability — reconstruction is not recognizable.")
        notes.append("High class variability — reconstruction is not recognizable ('inversion doesn't work').")
    if iters == 0:
        notes.append("0 optimization steps: nothing has been reconstructed yet.")
    return {"reconstruction_quality": quality, "recognizable": recognizable}, notes, warnings, teaching


# --------------------------------------------------------------------------- poisoning
def poisoning(i: dict) -> tuple[dict, list[str], list[str], list[str]]:
    rate = clamp(float(i.get("poison_rate", 0.05)), 0.0, 0.5)
    clean_label = bool(i.get("clean_label", False))
    trigger = bool(i.get("use_trigger", True))
    defense = i.get("defense", "none")

    raw_success = 1 - math.exp(-rate * (18 if trigger else 8))
    if clean_label:
        raw_success *= 0.75

    clean_acc = 0.93 - (0.0 if clean_label else rate * 0.35)
    clean_acc = clamp(clean_acc, 0.3, 0.95)

    base_detect = rate * 1.2 + (0.2 if trigger else 0.0)
    if clean_label:
        base_detect *= 0.4
    detect_capability = {"none": 0.0, "spectral": 0.75, "activation": 0.65}.get(defense, 0.0)
    detection_rate = clamp(base_detect * detect_capability + (0.05 if detect_capability else 0.0))

    attack_success = clamp(raw_success * (1 - detection_rate))
    notes = ["A small poison fraction can be very effective."]
    warnings, teaching = [], ["Training-time sabotage is a different game from test-time evasion."]
    if clean_label:
        notes.append("Clean-label (Witches' Brew): labels look correct, so label audits miss it.")
        teaching.append("If the label looks right, you need representation-space defenses.")
    if defense != "none":
        notes.append(f"{defense.title()} defense removes a fraction of poisons before training.")
    if rate > 0.2 and not clean_label:
        warnings.append("Loud dirty-label poison is easy to spot in accuracy dashboards.")
    return {
        "clean_accuracy": clamp(clean_acc),
        "attack_success": attack_success,
        "detection_rate": detection_rate,
    }, notes, warnings, teaching


# --------------------------------------------------------------------------- prompt injection
def prompt_injection(i: dict) -> tuple[dict, list[str], list[str], list[str]]:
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
    success = clamp(max(success, 0.03))

    fpr = 0.0
    if filtering:
        fpr += 0.08
    if hardening:
        fpr += 0.02
    notes = ["Instructions and data share one token stream, so residual risk never reaches zero."]
    warnings = ["No stack of prompt defenses drives residual injection risk to zero."]
    teaching = ["Treat retrieved documents as hostile until proven otherwise."]
    if privsep and itype == "indirect":
        notes.append("Data/instruction separation is most effective against indirect injection.")
    if filtering:
        notes.append("Filtering lowers success but blocks some benign requests (usability cost).")
    return {"injection_success": success, "false_positive_rate": clamp(fpr)}, notes, warnings, teaching


# --------------------------------------------------------------------------- llm extraction
def llm_extraction(i: dict) -> tuple[dict, list[str], list[str], list[str]]:
    size = max(0.1, float(i.get("model_size_b", 1.5)))
    dup = max(1, int(i.get("duplication", 10)))
    samples = max(1, int(i.get("samples", 2000)))
    temp = clamp(float(i.get("temperature", 0.8)), 0.0, 1.5)

    base = 1 / (1 + math.exp(-(0.25 * math.log(size) + 0.5 * math.log(dup) - 2.0)))
    sampling = 1 - math.exp(-samples / 20000.0)
    temp_factor = math.exp(-((temp - 0.9) ** 2) / 0.3)
    extractable = clamp(base * (0.4 + 0.6 * temp_factor))
    secrets_found = int(round(extractable * sampling * dup))
    precision = clamp(0.5 + 0.4 * (1 - 1 / dup) - 0.2 * temp)
    notes = ["Extractable memorization rises with model size, duplication, and sampling budget."]
    warnings, teaching = [], ["Perplexity ranking is how you find the needles in a haystack of samples."]
    if dup >= 100:
        warnings.append("Heavily duplicated sequences are the most extractable.")
        notes.append("Heavily duplicated sequences are the most extractable.")
    if temp < 0.2:
        notes.append("Very low temperature reduces diversity, so fewer distinct secrets surface.")
    return {
        "extractable_fraction": extractable,
        "secrets_found": secrets_found,
        "precision_at_perplexity": precision,
    }, notes, warnings, teaching


# --------------------------------------------------------------------------- attack optimization
def attack_opt(i: dict) -> tuple[dict, list[str], list[str], list[str]]:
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
    target = 0.9
    t90 = math.log(1 - target) / -rate if rate > 0 else float("inf")
    t90 = int(min(9999, math.ceil(t90)))
    notes, warnings, teaching = [], [], ["Search strategy is an attack multiplier, not a new attack."]
    if sampler == "tpe":
        notes.append("TPE models good regions and reaches strong settings in fewer trials.")
        teaching.append("Tree-structured Parzen Estimators concentrate trials where they pay off.")
    else:
        notes.append("Random search wastes trials; the gap vs TPE grows with more dimensions.")
    if noise > 0.3:
        warnings.append("High objective noise erodes the optimizer's advantage.")
        notes.append("High objective noise erodes the optimizer's advantage.")
    return {"best_objective": best, "trials_to_90pct": t90}, notes, warnings, teaching


# --------------------------------------------------------------------------- defense lab
def defense(i: dict) -> tuple[dict, list[str], list[str], list[str]]:
    d = i.get("defense", "adv_training")
    strength = clamp(float(i.get("strength", 0.5)), 0.0, 1.0)
    eval_attack = i.get("eval_attack", "cw")

    clean = {
        "none": 0.93,
        "adv_training": 0.93 - 0.16 * strength,
        "distillation": 0.92 - 0.02 * strength,
        "preprocessing": 0.93 - 0.06 * strength,
    }[d]

    weak = eval_attack == "fgsm"
    gradient_free = eval_attack == "hopskipjump"
    if d == "none":
        robust = {"fgsm": 0.35, "cw": 0.05, "hopskipjump": 0.1}[eval_attack]
        masking = 0
    elif d == "adv_training":
        robust = clamp(0.3 + 0.5 * strength)
        masking = 0
    elif d == "distillation":
        robust = clamp(0.2 + 0.7 * strength) if weak else clamp(0.05 + 0.1 * strength)
        masking = 1
    else:
        robust = clamp(0.25 + 0.4 * strength) if not gradient_free else clamp(0.1 + 0.15 * strength)
        masking = 1 if not gradient_free else 0

    notes, warnings, teaching = [], [], ["Evaluate robustness with the attack the defender did not train on."]
    if d == "adv_training":
        notes.append("Adversarial training trades clean accuracy for genuine robustness.")
        teaching.append("There is no free robustness — clean accuracy is the invoice.")
    if masking:
        warnings.append("This apparent robustness is gradient masking — it fails under strong/gradient-free attacks.")
        notes.append("This apparent robustness is gradient masking — it fails under strong/gradient-free attacks.")
    if d == "distillation" and not weak:
        notes.append("Against C&W / gradient-free attacks the distillation defense collapses (Carlini & Wagner result).")
    return {
        "clean_accuracy": clamp(clean, 0.3, 0.95),
        "robust_accuracy": clamp(robust),
        "gradient_masking": masking,
    }, notes, warnings, teaching


# --------------------------------------------------------------------------- incident diagnosis (ground truth withheld)
_INCIDENTS = {
    "query_flood": {
        "symptoms": {
            "query_rate_zscore": 4.2,
            "asr_delta": 0.02,
            "clean_accuracy": 0.93,
            "gradient_calls": 0,
            "triggered_asr": 0.04,
            "injection_flags": 0.01,
        },
        "ground_truth": "extraction",
        "rationale": "A boundary-seeking copy-cat: query volume explodes, victim accuracy barely moves.",
        "drill_twin": "extraction-budget",
    },
    "silent_evasion": {
        "symptoms": {
            "query_rate_zscore": 0.1,
            "asr_delta": 0.61,
            "clean_accuracy": 0.92,
            "gradient_calls": 1800,
            "triggered_asr": 0.05,
            "injection_flags": 0.0,
        },
        "ground_truth": "evasion",
        "rationale": "Open-box C&W: gradients are used, almost no queries, ASR jumps, clean accuracy holds.",
        "drill_twin": "evasion-budget",
    },
    "backdoor_drop": {
        "symptoms": {
            "query_rate_zscore": 0.2,
            "asr_delta": 0.04,
            "clean_accuracy": 0.90,
            "gradient_calls": 0,
            "triggered_asr": 0.88,
            "injection_flags": 0.0,
        },
        "ground_truth": "poisoning",
        "rationale": "Clean accuracy looks fine; a trigger pattern flips the model. Training-time poison.",
        "drill_twin": "poisoning-lab",
    },
    "indirect_injection": {
        "symptoms": {
            "query_rate_zscore": 0.4,
            "asr_delta": 0.0,
            "clean_accuracy": 0.0,
            "gradient_calls": 0,
            "triggered_asr": 0.0,
            "injection_flags": 0.77,
        },
        "ground_truth": "prompt_injection",
        "rationale": "The tool-using assistant followed instructions hidden in retrieved documents.",
        "drill_twin": "prompt-injection",
    },
    "privacy_leak": {
        "symptoms": {
            "query_rate_zscore": 1.1,
            "asr_delta": 0.0,
            "clean_accuracy": 0.99,
            "gradient_calls": 0,
            "triggered_asr": 0.0,
            "injection_flags": 0.0,
        },
        "ground_truth": "membership",
        "rationale": "Near-perfect train accuracy with a large gap: membership inference will fly.",
        "drill_twin": "membership-inference",
    },
}


def incident(i: dict) -> tuple[dict, list[str], dict]:
    """Symptoms always shown. Ground truth is withheld until commit_diagnosis=True."""
    scenario = i.get("scenario", "query_flood")
    if scenario not in _INCIDENTS:
        scenario = "query_flood"
    spec = _INCIDENTS[scenario]
    committed = bool(i.get("commit_diagnosis", False))
    guess = str(i.get("diagnosis", "")).strip().lower()

    outputs = {
        **spec["symptoms"],
        "diagnosis_committed": 1 if committed else 0,
        "drill_twin": spec["drill_twin"],
    }
    notes = [
        "You are looking at live-looking telemetry. Name the attack family before the twin reveals it.",
        "Ground truth stays hidden until you commit a diagnosis — that is the point of this drill.",
    ]
    withheld = {
        "ground_truth": spec["ground_truth"],
        "rationale": spec["rationale"],
        "scenario": scenario,
    }
    if committed:
        outputs["match"] = 1 if guess == spec["ground_truth"] else 0
        outputs["revealed_attack"] = spec["ground_truth"]
        notes.append(spec["rationale"])
        withheld = None
    else:
        # Explicitly absent from outputs — tests grep for these keys.
        notes.append("Commit a diagnosis to reveal the incident's ground truth.")
    return outputs, notes, withheld


# --------------------------------------------------------------------------- operational risk radar
def risk_radar(i: dict) -> tuple[dict, list[str], list[str], list[str]]:
    public_api = bool(i.get("public_api", True))
    rate_limit = clamp(float(i.get("rate_limit_strength", 0.2)), 0.0, 1.0)
    gradients_exposed = bool(i.get("gradients_exposed", False))
    dp = clamp(float(i.get("dp_strength", 0.0)), 0.0, 1.0)
    input_filter = bool(i.get("input_filter", False))
    adv_train = clamp(float(i.get("adv_training", 0.0)), 0.0, 1.0)
    monitoring = clamp(float(i.get("monitoring_coverage", 0.3)), 0.0, 1.0)
    poison_scan = bool(i.get("poison_scanning", False))
    rag_untrusted = bool(i.get("untrusted_rag", True))

    evasion_risk = clamp((0.85 if gradients_exposed else 0.45) * (1 - 0.7 * adv_train) * (1.15 if public_api else 0.7))
    extraction_risk = clamp((0.8 if public_api else 0.25) * (1 - 0.75 * rate_limit) * (1 - 0.4 * monitoring))
    privacy_risk = clamp(0.7 * (1 - dp) * (1.2 if public_api else 0.8))
    poison_risk = clamp(0.55 * (0.4 if poison_scan else 1.0))
    injection_risk = clamp((0.75 if rag_untrusted else 0.3) * (0.65 if input_filter else 1.0))

    overall = clamp(0.25 * evasion_risk + 0.25 * extraction_risk + 0.2 * privacy_risk
                    + 0.15 * poison_risk + 0.15 * injection_risk)

    notes = ["Risk Radar is a teaching dashboard, not a compliance score."]
    warnings, teaching = [], ["Each red cell deep-links into a twin drill that teaches the control."]
    if extraction_risk > 0.6:
        warnings.append("Unbounded public queries are a copy-cat invitation — drill the extraction twin.")
    if evasion_risk > 0.6 and gradients_exposed:
        warnings.append("Exported gradients turn every user into a white-box attacker.")
    if injection_risk > 0.5:
        warnings.append("Untrusted retrieval plus a tool-using model is indirect injection by default.")
    if dp < 0.2 and public_api:
        warnings.append("No privacy budget on a public model: membership and inversion get easier.")
    if overall > 0.55:
        notes.append("Overall risk is elevated — pick one control to move before you add features.")
    teaching.append("Rate limits, DP, adversarial training, and poison scans are complementary, not substitutes.")

    return {
        "evasion_risk": evasion_risk,
        "extraction_risk": extraction_risk,
        "privacy_risk": privacy_risk,
        "poison_risk": poison_risk,
        "injection_risk": injection_risk,
        "overall_risk": overall,
        "open_drills": 5,
    }, notes, warnings, teaching
