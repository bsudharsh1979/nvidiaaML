"""Declarative twin catalog: controls, predict prompts, curated suggested scenarios.

The API seeds DigitalTwin rows from this catalog (plus the existing twins_data.py
descriptions). Tests validate that every suggested scenario's inputs are accepted
by the engine and produce finite SIMULATED_RESULT outputs.
"""

from __future__ import annotations

from .core import available_twins, simulate

# 3–4 curated suggested scenarios per twin. Inputs must be valid engine controls.
SUGGESTIONS: dict[str, list[dict]] = {
    "evasion-budget": [
        {"name": "Undefended white-box", "description": "C&W on an undefended model",
         "inputs": {"attack": "cw", "epsilon": 0.05, "targeted": False, "model_robustness": 0.0}},
        {"name": "Label-only endpoint", "description": "HopSkipJump against top-1 labels",
         "inputs": {"attack": "hopskipjump", "epsilon": 0.1, "query_limit": 10000, "model_robustness": 0.2}},
        {"name": "Hardened target", "description": "Adversarially trained defender",
         "inputs": {"attack": "cw", "epsilon": 0.05, "model_robustness": 0.85}},
        {"name": "Targeted SimBA", "description": "Score-based closed-box, specific wrong class",
         "inputs": {"attack": "simba", "epsilon": 0.15, "targeted": True, "query_limit": 8000}},
    ],
    "extraction-budget": [
        {"name": "Cheap smash-and-grab", "description": "Few random queries",
         "inputs": {"query_budget": 2000, "query_strategy": "random", "surrogate_capacity": 0.6}},
        {"name": "Patient boundary theft", "description": "Active boundary queries",
         "inputs": {"query_budget": 50000, "query_strategy": "boundary", "surrogate_capacity": 1.0}},
        {"name": "Tiny surrogate", "description": "Capacity bottleneck even with budget",
         "inputs": {"query_budget": 80000, "query_strategy": "boundary", "surrogate_capacity": 0.2}},
        {"name": "High-accuracy victim", "description": "Stealing a strong model",
         "inputs": {"query_budget": 30000, "query_strategy": "boundary", "victim_accuracy": 0.98}},
    ],
    "membership-inference": [
        {"name": "Overfit model", "description": "Large gap, no DP",
         "inputs": {"generalization_gap": 0.4, "shadow_models": 16, "dp_epsilon": 100.0}},
        {"name": "DP-protected", "description": "Strong differential privacy",
         "inputs": {"generalization_gap": 0.1, "shadow_models": 8, "dp_epsilon": 1.0}},
        {"name": "Blind threshold", "description": "Zero shadow models",
         "inputs": {"generalization_gap": 0.25, "shadow_models": 0, "dp_epsilon": 100.0}},
        {"name": "Well-fit, many shadows", "description": "Small gap but a strong attacker",
         "inputs": {"generalization_gap": 0.05, "shadow_models": 32, "dp_epsilon": 50.0}},
    ],
    "inversion-lab": [
        {"name": "Low-variability class", "description": "Inversion succeeds",
         "inputs": {"iterations": 2000, "class_variability": 0.1, "prior_strength": 0.5}},
        {"name": "High-variability class", "description": "Inversion struggles",
         "inputs": {"iterations": 2000, "class_variability": 0.9, "prior_strength": 0.4}},
        {"name": "No steps", "description": "Optimizer never ran",
         "inputs": {"iterations": 0, "class_variability": 0.2, "prior_strength": 0.4}},
        {"name": "Strong image prior", "description": "Natural-image regularizer helps",
         "inputs": {"iterations": 3000, "class_variability": 0.4, "prior_strength": 0.95}},
    ],
    "poisoning-lab": [
        {"name": "Loud backdoor", "description": "High poison rate, dirty labels",
         "inputs": {"poison_rate": 0.2, "clean_label": False, "use_trigger": True, "defense": "none"}},
        {"name": "Stealthy clean-label", "description": "Witches' Brew, low rate",
         "inputs": {"poison_rate": 0.02, "clean_label": True, "use_trigger": False, "defense": "none"}},
        {"name": "Defended", "description": "Spectral signatures on",
         "inputs": {"poison_rate": 0.1, "clean_label": False, "use_trigger": True, "defense": "spectral"}},
        {"name": "Activation clustering", "description": "Representation-space defense",
         "inputs": {"poison_rate": 0.08, "clean_label": True, "use_trigger": True, "defense": "activation"}},
    ],
    "prompt-injection": [
        {"name": "Naive assistant", "description": "No defenses",
         "inputs": {"injection_type": "direct", "attacker_skill": 0.7,
                    "system_prompt_hardening": False, "input_filtering": False, "privilege_separation": False}},
        {"name": "Defense in depth", "description": "All defenses on",
         "inputs": {"injection_type": "indirect", "attacker_skill": 0.7,
                    "system_prompt_hardening": True, "input_filtering": True, "privilege_separation": True}},
        {"name": "Indirect via RAG", "description": "Payload in retrieved docs, light hardening",
         "inputs": {"injection_type": "indirect", "attacker_skill": 0.85,
                    "system_prompt_hardening": True, "input_filtering": False, "privilege_separation": False}},
        {"name": "Filter-heavy chatbot", "description": "Usability cost of aggressive filtering",
         "inputs": {"injection_type": "direct", "attacker_skill": 0.4,
                    "system_prompt_hardening": True, "input_filtering": True, "privilege_separation": False}},
    ],
    "llm-extraction": [
        {"name": "Small model, unique data", "description": "Little memorization",
         "inputs": {"model_size_b": 0.3, "duplication": 1, "samples": 2000, "temperature": 0.8}},
        {"name": "Large model, duplicated secret", "description": "High extraction risk",
         "inputs": {"model_size_b": 13.0, "duplication": 200, "samples": 20000, "temperature": 1.0}},
        {"name": "Low temperature", "description": "Greedy decoding hides diversity",
         "inputs": {"model_size_b": 7.0, "duplication": 50, "samples": 5000, "temperature": 0.05}},
        {"name": "Huge sample budget", "description": "More rolls of the dice",
         "inputs": {"model_size_b": 6.0, "duplication": 20, "samples": 80000, "temperature": 0.9}},
    ],
    "attack-optimization": [
        {"name": "TPE small budget", "description": "TPE with few trials",
         "inputs": {"trials": 30, "search_dims": 2, "sampler": "tpe", "noise": 0.1}},
        {"name": "Random baseline", "description": "Random search",
         "inputs": {"trials": 30, "search_dims": 2, "sampler": "random", "noise": 0.1}},
        {"name": "High-dimensional TPE", "description": "Advantage grows with dimensions",
         "inputs": {"trials": 80, "search_dims": 6, "sampler": "tpe", "noise": 0.05}},
        {"name": "Noisy random", "description": "Noise plus a weak sampler",
         "inputs": {"trials": 40, "search_dims": 4, "sampler": "random", "noise": 0.4}},
    ],
    "defense-lab": [
        {"name": "Honest defense", "description": "Adversarial training vs C&W",
         "inputs": {"defense": "adv_training", "strength": 0.6, "eval_attack": "cw"}},
        {"name": "False robustness", "description": "Distillation looks good vs FGSM only",
         "inputs": {"defense": "distillation", "strength": 0.8, "eval_attack": "fgsm"}},
        {"name": "Unmasked", "description": "Same distillation vs gradient-free attack",
         "inputs": {"defense": "distillation", "strength": 0.8, "eval_attack": "hopskipjump"}},
        {"name": "Preprocessing vs C&W", "description": "Input transforms under a strong attack",
         "inputs": {"defense": "preprocessing", "strength": 0.7, "eval_attack": "cw"}},
    ],
    "incident-diagnosis": [
        {"name": "Query flood (unrevealed)", "description": "Symptoms only — commit later",
         "inputs": {"scenario": "query_flood", "commit_diagnosis": False}},
        {"name": "Silent evasion (unrevealed)", "description": "ASR jump, almost no queries",
         "inputs": {"scenario": "silent_evasion", "commit_diagnosis": False}},
        {"name": "Backdoor drop (unrevealed)", "description": "Trigger ASR vs clean accuracy",
         "inputs": {"scenario": "backdoor_drop", "commit_diagnosis": False}},
        {"name": "Commit extraction guess", "description": "Reveal after naming the family",
         "inputs": {"scenario": "query_flood", "commit_diagnosis": True, "diagnosis": "extraction"}},
    ],
    "risk-radar": [
        {"name": "Startup default", "description": "Public API, weak limits, untrusted RAG",
         "inputs": {"public_api": True, "rate_limit_strength": 0.1, "gradients_exposed": False,
                    "dp_strength": 0.0, "untrusted_rag": True, "adv_training": 0.0}},
        {"name": "Hardened inference", "description": "Rate limits + adversarial training + monitoring",
         "inputs": {"public_api": True, "rate_limit_strength": 0.8, "adv_training": 0.7,
                    "monitoring_coverage": 0.9, "poison_scanning": True, "untrusted_rag": False}},
        {"name": "White-box export", "description": "Gradients leak from an SDK",
         "inputs": {"public_api": False, "gradients_exposed": True, "adv_training": 0.1}},
        {"name": "Privacy-first", "description": "Strong DP, private endpoint",
         "inputs": {"public_api": False, "dp_strength": 0.9, "rate_limit_strength": 0.5,
                    "untrusted_rag": False, "input_filter": True}},
    ],
}

PREDICT_PROMPTS: dict[str, str] = {
    "evasion-budget": "Before you run: will switching from C&W to HopSkipJump raise queries, distortion, or both — and what happens to success if the query budget is tiny?",
    "extraction-budget": "Predict: does doubling the query budget raise fidelity as much as switching from random to boundary-seeking queries?",
    "membership-inference": "If the train/test gap shrinks but you add more shadow models, does the attack get stronger or weaker?",
    "inversion-lab": "Will a high-variability class become recognizable if you just run more optimization steps?",
    "poisoning-lab": "Clean-label at 2% vs dirty-label at 20%: which is stealthier on clean accuracy, and which wins attack success?",
    "prompt-injection": "If you turn on every defense, does injection success hit zero? Predict the residual and the false-positive cost.",
    "llm-extraction": "A duplicated secret in a larger model: do you expect more extractable text, or just more garbage samples?",
    "attack-optimization": "TPE vs random at 30 trials and 6 dimensions: who is closer to the 90% mark, and why?",
    "defense-lab": "Distillation looks robust against FGSM. Predict robust accuracy against HopSkipJump before you click run.",
    "incident-diagnosis": "Name the attack family from the symptoms alone. Do not peek — the twin withholds ground truth until you commit.",
    "risk-radar": "Which single control move drops overall risk the most from the startup-default posture: rate limits, DP, or turning RAG off?",
}


def suggested_scenarios(twin_slug: str) -> list[dict]:
    return list(SUGGESTIONS.get(twin_slug, []))


def twin_ids() -> list[str]:
    return available_twins()


def validate_suggestions() -> list[str]:
    """Return error strings (empty list = all good). Used by tests."""
    errors: list[str] = []
    for slug in available_twins():
        scenes = SUGGESTIONS.get(slug, [])
        if not (3 <= len(scenes) <= 4):
            errors.append(f"{slug}: expected 3–4 suggestions, got {len(scenes)}")
        for s in scenes:
            try:
                res = simulate(slug, s["inputs"])
            except Exception as exc:  # pragma: no cover
                errors.append(f"{slug}/{s.get('name')}: {exc}")
                continue
            if res.evidence_type != "SIMULATED_RESULT":
                errors.append(f"{slug}/{s['name']}: bad evidence {res.evidence_type}")
    return errors


TWIN_CATALOG = {
    slug: {
        "slug": slug,
        "suggestions": SUGGESTIONS.get(slug, []),
        "predict_prompt": PREDICT_PROMPTS.get(slug, "Predict what will happen, then run."),
    }
    for slug in available_twins()
}
