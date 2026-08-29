"""Digital-twin (attack/defense simulator) catalog.

Declarative definitions consumed by BOTH the web UI (to render controls/charts) and the
`TwinStateEngine` (to compute outputs). Every twin output is SIMULATED_RESULT and is meant to
teach direction and trade-offs, not to predict a specific real model's numbers.
"""
from __future__ import annotations


def _num(key, label, lo, hi, step, default, unit="", help=""):
    return {"key": key, "label": label, "type": "number", "min": lo, "max": hi,
            "step": step, "default": default, "unit": unit, "help": help}


def _choice(key, label, options, default, help=""):
    return {"key": key, "label": label, "type": "choice", "options": options,
            "default": default, "help": help}


def _bool(key, label, default, help=""):
    return {"key": key, "label": label, "type": "boolean", "default": default, "help": help}


def _m(key, label, unit="", help=""):
    return {"key": key, "label": label, "unit": unit, "help": help}


TWINS: list[dict] = [
    {
        "slug": "evasion-budget",
        "title": "Evasion Attack Twin — Open-Box vs Closed-Box",
        "subtitle": "The flagship twin: gradient access vs query-only",
        "family": "Evasion",
        "description": "Explore how attack knowledge, perturbation budget, and target choice trade "
            "off against attack success, distortion, query cost, and detectability.",
        "concept_slugs": ["open-box-attack", "closed-box-attack", "perturbation-budget",
                          "carlini-wagner", "hopskipjump", "simba", "targeted-vs-untargeted"],
        "controls": [
            _choice("attack", "Attack", [
                {"value": "cw", "label": "Carlini & Wagner (open-box, L2)"},
                {"value": "fgsm", "label": "FGSM (open-box, L∞)"},
                {"value": "simba", "label": "SimBA (closed-box, score)"},
                {"value": "hopskipjump", "label": "HopSkipJump (closed-box, decision)"},
            ], "cw", "Open-box attacks use gradients; closed-box attacks spend queries."),
            _num("epsilon", "Perturbation budget ε", 0.0, 1.0, 0.01, 0.05, "L∞/L2",
                 "Maximum allowed change to the input."),
            _bool("targeted", "Targeted", False, "Force one specific wrong class (harder)."),
            _num("query_limit", "Query limit", 0, 50000, 100, 5000, "queries",
                 "Only affects closed-box attacks."),
            _num("model_robustness", "Defender robustness", 0.0, 1.0, 0.05, 0.2, "",
                 "0 = undefended, 1 = adversarially trained."),
        ],
        "metrics": [
            _m("attack_success_rate", "Attack success rate", "", "Fraction of inputs misclassified."),
            _m("l2_distortion", "L2 distortion", "", "Total energy of the perturbation."),
            _m("linf_distortion", "L∞ distortion", "", "Largest single-pixel change."),
            _m("queries_used", "Queries used", "queries", "0 for open-box (gradient) attacks."),
            _m("confidence_drop", "True-class confidence drop", "", ""),
            _m("detectability", "Detectability", "", "Higher = easier for defenders to notice."),
        ],
        "presets": [
            {"name": "Undefended white-box", "description": "C&W on an undefended model",
             "inputs": {"attack": "cw", "epsilon": 0.05, "targeted": False, "model_robustness": 0.0}},
            {"name": "Label-only endpoint", "description": "Only top-1 labels are exposed",
             "inputs": {"attack": "hopskipjump", "epsilon": 0.1, "query_limit": 10000, "model_robustness": 0.2}},
            {"name": "Hardened target", "description": "Adversarially trained defender",
             "inputs": {"attack": "cw", "epsilon": 0.05, "model_robustness": 0.85}},
        ],
        "teaching_notes": "No attack universally wins. Open-box needs gradients but is cheap and "
            "precise; closed-box needs no gradients but pays in queries and detectability. Targeted "
            "attacks and robust defenders both raise the required distortion.",
        "order_index": 1,
    },
    {
        "slug": "extraction-budget",
        "title": "Model Extraction Twin",
        "subtitle": "Query budget vs stolen-model fidelity",
        "family": "Extraction",
        "description": "See how many queries it takes to steal a usable copy-cat, and how fidelity, "
            "accuracy, and agreement differ.",
        "concept_slugs": ["model-extraction", "fidelity-vs-accuracy", "query-budget", "decision-boundary"],
        "controls": [
            _num("query_budget", "Query budget", 100, 200000, 100, 10000, "queries", ""),
            _choice("query_strategy", "Query strategy", [
                {"value": "random", "label": "Random inputs"},
                {"value": "boundary", "label": "Boundary-seeking (active)"},
            ], "boundary", "Boundary queries are far more sample-efficient."),
            _num("surrogate_capacity", "Surrogate capacity", 0.1, 1.5, 0.05, 0.8, "",
                 "Copy-cat model capacity relative to the victim."),
            _num("victim_accuracy", "Victim accuracy", 0.5, 1.0, 0.01, 0.92, "", ""),
        ],
        "metrics": [
            _m("fidelity", "Fidelity (agreement)", "", "How often the copy matches the victim."),
            _m("copy_accuracy", "Copy accuracy", "", "How often the copy is right on ground truth."),
            _m("cost_usd", "Est. query cost", "USD", "At an assumed per-query price."),
            _m("detectability", "Detectability", "", "Query volume anomaly."),
        ],
        "presets": [
            {"name": "Cheap smash-and-grab", "description": "Few random queries",
             "inputs": {"query_budget": 2000, "query_strategy": "random", "surrogate_capacity": 0.6}},
            {"name": "Patient boundary theft", "description": "Active boundary queries",
             "inputs": {"query_budget": 50000, "query_strategy": "boundary", "surrogate_capacity": 1.0}},
        ],
        "teaching_notes": "Fidelity (matching the victim) and accuracy (being right) are different goals; "
            "boundary-seeking queries reach high fidelity with far fewer queries than random sampling.",
        "order_index": 2,
    },
    {
        "slug": "membership-inference",
        "title": "Membership Inference Twin",
        "subtitle": "Overfitting drives privacy leakage",
        "family": "Privacy",
        "description": "Vary the train/test confidence gap and see how reliably an attacker can tell "
            "whether a record was in training.",
        "concept_slugs": ["membership-inference", "overfitting-leakage", "shadow-model"],
        "controls": [
            _num("generalization_gap", "Train/test gap", 0.0, 0.6, 0.01, 0.15, "",
                 "Difference in confidence on seen vs unseen data."),
            _num("shadow_models", "Shadow models", 0, 32, 1, 8, "",
                 "0 = blind threshold attack; more = stronger attack classifier."),
            _num("dp_epsilon", "DP epsilon (∞ = off)", 0.1, 100.0, 0.1, 100.0, "",
                 "Lower = stronger differential privacy = less leakage."),
        ],
        "metrics": [
            _m("auc", "Attack AUC", "", "0.5 = random guessing."),
            _m("tpr_at_low_fpr", "TPR @ 1% FPR", "", "Worst-case leakage metric."),
            _m("attacker_advantage", "Attacker advantage", "", "AUC-based advantage over chance."),
        ],
        "presets": [
            {"name": "Overfit model", "description": "Large gap, no DP",
             "inputs": {"generalization_gap": 0.4, "shadow_models": 16, "dp_epsilon": 100.0}},
            {"name": "DP-protected", "description": "Strong differential privacy",
             "inputs": {"generalization_gap": 0.1, "shadow_models": 8, "dp_epsilon": 1.0}},
        ],
        "teaching_notes": "Privacy leakage tracks the generalization gap. Shadow models sharpen the "
            "attack; differential privacy provably caps the attacker's advantage.",
        "order_index": 3,
    },
    {
        "slug": "inversion-lab",
        "title": "Model Inversion Twin (MIFace)",
        "subtitle": "When reconstruction works — and when it doesn't",
        "family": "Privacy",
        "description": "Reconstruct a class prototype by optimizing an input to maximize class "
            "confidence, and see why diverse classes resist inversion.",
        "concept_slugs": ["model-inversion", "overfitting-leakage"],
        "controls": [
            _num("iterations", "Optimization steps", 0, 5000, 50, 1500, "", ""),
            _num("class_variability", "Class variability", 0.0, 1.0, 0.05, 0.3, "",
                 "Low = a canonical look (e.g. one digit); high = diverse class."),
            _num("prior_strength", "Image prior strength", 0.0, 1.0, 0.05, 0.4, "",
                 "Regularization toward natural images."),
        ],
        "metrics": [
            _m("reconstruction_quality", "Reconstruction quality", "", "0..1 similarity to class prototype."),
            _m("recognizable", "Recognizable?", "", "1 if a human would recognize the class."),
        ],
        "presets": [
            {"name": "Low-variability class", "description": "Inversion succeeds",
             "inputs": {"iterations": 2000, "class_variability": 0.1, "prior_strength": 0.5}},
            {"name": "High-variability class", "description": "Inversion struggles",
             "inputs": {"iterations": 2000, "class_variability": 0.9, "prior_strength": 0.4}},
        ],
        "teaching_notes": "Inversion recovers a class's central tendency, not individual samples. It "
            "works on low-variability classes and largely fails on diverse ones.",
        "order_index": 4,
    },
    {
        "slug": "poisoning-lab",
        "title": "Data Poisoning Twin",
        "subtitle": "Poison rate vs clean accuracy vs attack success",
        "family": "Poisoning",
        "description": "Balance how much data you poison against staying stealthy (clean accuracy) and "
            "how a defense changes the outcome.",
        "concept_slugs": ["data-poisoning", "backdoor-trigger", "witches-brew", "poisoning-defenses"],
        "controls": [
            _num("poison_rate", "Poison rate", 0.0, 0.5, 0.005, 0.05, "fraction",
                 "Fraction of training data poisoned."),
            _bool("clean_label", "Clean-label (Witches' Brew)", False,
                  "Keep labels correct via gradient matching (stealthier)."),
            _bool("use_trigger", "Backdoor trigger", True, "Plant a trigger pattern."),
            _choice("defense", "Defense", [
                {"value": "none", "label": "None"},
                {"value": "spectral", "label": "Spectral signatures"},
                {"value": "activation", "label": "Activation clustering"},
            ], "none", "Detection defenses remove suspicious samples."),
        ],
        "metrics": [
            _m("clean_accuracy", "Clean accuracy", "", "Accuracy on normal inputs (stealth)."),
            _m("attack_success", "Attack success", "", "Backdoor/target success rate."),
            _m("detection_rate", "Poison detection rate", "", "Fraction of poisons the defense catches."),
        ],
        "presets": [
            {"name": "Loud backdoor", "description": "High poison rate, dirty labels",
             "inputs": {"poison_rate": 0.2, "clean_label": False, "use_trigger": True, "defense": "none"}},
            {"name": "Stealthy clean-label", "description": "Witches' Brew, low rate",
             "inputs": {"poison_rate": 0.02, "clean_label": True, "use_trigger": False, "defense": "none"}},
            {"name": "Defended", "description": "Spectral signatures on",
             "inputs": {"poison_rate": 0.1, "clean_label": False, "use_trigger": True, "defense": "spectral"}},
        ],
        "teaching_notes": "A little poison goes a long way, but louder attacks are easier to detect. "
            "Clean-label attacks trade attack strength for stealth against label audits and defenses.",
        "order_index": 5,
    },
    {
        "slug": "prompt-injection",
        "title": "LLM Prompt Injection Twin",
        "subtitle": "Defense-in-depth, not a silver bullet",
        "family": "LLM Security",
        "description": "Stack defenses against direct and indirect prompt injection and watch the "
            "residual success probability — which never reaches zero.",
        "concept_slugs": ["prompt-injection", "instruction-tuning"],
        "controls": [
            _choice("injection_type", "Injection type", [
                {"value": "direct", "label": "Direct (in the user turn)"},
                {"value": "indirect", "label": "Indirect (in retrieved data)"},
            ], "direct", ""),
            _num("attacker_skill", "Attacker skill", 0.0, 1.0, 0.05, 0.6, "", ""),
            _bool("system_prompt_hardening", "System-prompt hardening", True, ""),
            _bool("input_filtering", "Input/output filtering", False, ""),
            _bool("privilege_separation", "Data/instruction separation", False, ""),
        ],
        "metrics": [
            _m("injection_success", "Injection success prob.", "", "Residual risk after defenses."),
            _m("false_positive_rate", "Benign requests blocked", "", "Usability cost of filtering."),
        ],
        "presets": [
            {"name": "Naive assistant", "description": "No defenses",
             "inputs": {"injection_type": "direct", "attacker_skill": 0.7,
                        "system_prompt_hardening": False, "input_filtering": False, "privilege_separation": False}},
            {"name": "Defense in depth", "description": "All defenses on",
             "inputs": {"injection_type": "indirect", "attacker_skill": 0.7,
                        "system_prompt_hardening": True, "input_filtering": True, "privilege_separation": True}},
        ],
        "teaching_notes": "Because instructions and data share one token stream, no single defense "
            "eliminates injection. Layering reduces success but adds usability cost (blocked benign requests).",
        "order_index": 6,
    },
    {
        "slug": "llm-extraction",
        "title": "LLM Training-Data Extraction Twin",
        "subtitle": "Memorization scales with size, duplication, and sampling",
        "family": "LLM Security",
        "description": "Vary model size, corpus duplication, and sampling to see how much memorized "
            "text becomes extractable, and how perplexity ranking surfaces it.",
        "concept_slugs": ["llm-data-extraction", "overfitting-leakage"],
        "controls": [
            _num("model_size_b", "Model size", 0.1, 175.0, 0.1, 1.5, "B params", ""),
            _num("duplication", "Corpus duplication", 1, 1000, 1, 10, "copies",
                 "How many times a secret appears in training."),
            _num("samples", "Generations sampled", 10, 100000, 10, 2000, "", ""),
            _num("temperature", "Sampling temperature", 0.0, 1.5, 0.05, 0.8, "", ""),
        ],
        "metrics": [
            _m("extractable_fraction", "Extractable memorization", "", "Fraction of secrets recoverable."),
            _m("secrets_found", "Secrets found", "", "Given the sampling budget."),
            _m("precision_at_perplexity", "Precision @ perplexity rank", "", "Quality of perplexity ranking."),
        ],
        "presets": [
            {"name": "Small model, unique data", "description": "Little memorization",
             "inputs": {"model_size_b": 0.3, "duplication": 1, "samples": 2000, "temperature": 0.8}},
            {"name": "Large model, duplicated secret", "description": "High extraction risk",
             "inputs": {"model_size_b": 13.0, "duplication": 200, "samples": 20000, "temperature": 1.0}},
        ],
        "teaching_notes": "Extractable memorization rises with model size, with how often a sequence is "
            "duplicated, and with sampling budget. Perplexity ranking is how you find the needles.",
        "order_index": 7,
    },
    {
        "slug": "attack-optimization",
        "title": "Attack Optimization Twin (Optuna / TPE)",
        "subtitle": "Smart search beats manual tuning",
        "family": "Optimization",
        "description": "Compare TPE (Optuna) against random search for tuning an attack's "
            "hyperparameters under a fixed trial budget.",
        "concept_slugs": ["attack-optimization", "simba", "hopskipjump"],
        "controls": [
            _num("trials", "Trial budget", 5, 500, 5, 50, "trials", ""),
            _num("search_dims", "Search dimensions", 1, 8, 1, 2, "", "Hyperparameters being tuned."),
            _choice("sampler", "Sampler", [
                {"value": "tpe", "label": "TPE (Optuna)"},
                {"value": "random", "label": "Random search"},
            ], "tpe", ""),
            _num("noise", "Objective noise", 0.0, 0.5, 0.01, 0.1, "", "Evaluation noise per trial."),
        ],
        "metrics": [
            _m("best_objective", "Best objective found", "", "Higher is better (e.g. attack success)."),
            _m("trials_to_90pct", "Trials to reach 90%", "trials", ""),
        ],
        "presets": [
            {"name": "TPE small budget", "description": "TPE with few trials",
             "inputs": {"trials": 30, "search_dims": 2, "sampler": "tpe", "noise": 0.1}},
            {"name": "Random baseline", "description": "Random search",
             "inputs": {"trials": 30, "search_dims": 2, "sampler": "random", "noise": 0.1}},
        ],
        "teaching_notes": "TPE reaches strong attack settings in fewer trials than random search, and "
            "the advantage grows with the number of hyperparameters — but noise erodes it.",
        "order_index": 8,
    },
    {
        "slug": "defense-lab",
        "title": "Defense Twin — Robustness/Accuracy Trade-off",
        "subtitle": "There is no free robustness",
        "family": "Defense",
        "description": "Apply defenses and watch clean accuracy trade against robust accuracy — and see "
            "which 'defenses' are really gradient masking.",
        "concept_slugs": ["adversarial-training", "defensive-distillation", "poisoning-defenses"],
        "controls": [
            _choice("defense", "Defense", [
                {"value": "none", "label": "None"},
                {"value": "adv_training", "label": "Adversarial training"},
                {"value": "distillation", "label": "Defensive distillation"},
                {"value": "preprocessing", "label": "Input preprocessing"},
            ], "adv_training", ""),
            _num("strength", "Defense strength", 0.0, 1.0, 0.05, 0.5, "", ""),
            _choice("eval_attack", "Evaluation attack", [
                {"value": "fgsm", "label": "FGSM (weak, gradient)"},
                {"value": "cw", "label": "C&W (strong)"},
                {"value": "hopskipjump", "label": "HopSkipJump (gradient-free)"},
            ], "cw", "Weak/gradient attacks overstate masking defenses."),
        ],
        "metrics": [
            _m("clean_accuracy", "Clean accuracy", "", ""),
            _m("robust_accuracy", "Robust accuracy", "", "Accuracy under the evaluation attack."),
            _m("gradient_masking", "Gradient-masking flag", "", "1 if apparent robustness is fake."),
        ],
        "presets": [
            {"name": "Honest defense", "description": "Adversarial training vs C&W",
             "inputs": {"defense": "adv_training", "strength": 0.6, "eval_attack": "cw"}},
            {"name": "False robustness", "description": "Distillation looks good vs FGSM only",
             "inputs": {"defense": "distillation", "strength": 0.8, "eval_attack": "fgsm"}},
            {"name": "Unmasked", "description": "Same distillation vs gradient-free attack",
             "inputs": {"defense": "distillation", "strength": 0.8, "eval_attack": "hopskipjump"}},
        ],
        "teaching_notes": "Real defenses (adversarial training) cost clean accuracy for robustness. "
            "Distillation looks robust against gradient attacks but collapses under gradient-free ones "
            "— that's gradient masking, not robustness.",
        "order_index": 9,
    },
    {
        "slug": "incident-diagnosis",
        "title": "Incident Diagnosis Twin",
        "subtitle": "Name the attack family before the twin reveals it",
        "family": "Operations",
        "description": "Live-looking telemetry with the ground truth withheld until you commit a diagnosis. "
            "Query floods, silent evasion, backdoors, injection, and privacy leaks do not share a patch.",
        "concept_slugs": ["threat-model", "model-extraction", "open-box-attack", "data-poisoning",
                          "prompt-injection", "membership-inference"],
        "controls": [
            _choice("scenario", "Incident", [
                {"value": "query_flood", "label": "Query volume spike"},
                {"value": "silent_evasion", "label": "ASR jump, almost no queries"},
                {"value": "backdoor_drop", "label": "Trigger ASR vs clean accuracy"},
                {"value": "indirect_injection", "label": "Tool-using assistant misbehaves"},
                {"value": "privacy_leak", "label": "Train accuracy suspiciously perfect"},
            ], "query_flood", "Symptoms change with the scenario. Ground truth stays hidden."),
            _choice("diagnosis", "Your diagnosis", [
                {"value": "extraction", "label": "Extraction / copy-cat"},
                {"value": "evasion", "label": "Evasion"},
                {"value": "poisoning", "label": "Poisoning / backdoor"},
                {"value": "prompt_injection", "label": "Prompt injection"},
                {"value": "membership", "label": "Membership inference"},
            ], "extraction", "Commit this before revealing."),
            _bool("commit_diagnosis", "Commit diagnosis (reveal ground truth)", False,
                  "Leave off until you are willing to be scored."),
        ],
        "metrics": [
            _m("query_rate_zscore", "Query-rate z-score", "", ""),
            _m("asr_delta", "Attack-success delta", "", ""),
            _m("clean_accuracy", "Clean accuracy", "", ""),
            _m("triggered_asr", "Triggered ASR", "", ""),
            _m("injection_flags", "Injection flags", "", ""),
            _m("diagnosis_committed", "Committed?", "", "1 after you commit."),
            _m("match", "Diagnosis match", "", "Only after commit."),
        ],
        "presets": [
            {"name": "Query flood (unrevealed)", "description": "Symptoms only",
             "inputs": {"scenario": "query_flood", "commit_diagnosis": False}},
            {"name": "Silent evasion (unrevealed)", "description": "ASR jump, almost no queries",
             "inputs": {"scenario": "silent_evasion", "commit_diagnosis": False}},
            {"name": "Backdoor drop (unrevealed)", "description": "Trigger vs clean",
             "inputs": {"scenario": "backdoor_drop", "commit_diagnosis": False}},
            {"name": "Commit an extraction guess", "description": "Reveal after naming the family",
             "inputs": {"scenario": "query_flood", "commit_diagnosis": True, "diagnosis": "extraction"}},
        ],
        "teaching_notes": "Do not patch until you can name the family. Ground truth is withheld on purpose.",
        "predict_prompt": "Name the attack family from the symptoms alone. The twin will not hint until you commit.",
        "order_index": 10,
    },
    {
        "slug": "risk-radar",
        "title": "Operational Risk Radar",
        "subtitle": "One picture of residual attack surface",
        "family": "Operations",
        "description": "Move production controls and watch evasion, extraction, privacy, poison, and injection "
            "risk move. Teaching dashboard — not a compliance certificate.",
        "concept_slugs": ["threat-model", "adversarial-training", "prompt-injection", "query-budget"],
        "controls": [
            _bool("public_api", "Public predict API", True, ""),
            _num("rate_limit_strength", "Rate-limit strength", 0.0, 1.0, 0.05, 0.2, "", ""),
            _bool("gradients_exposed", "Gradients exposed (SDK)", False, ""),
            _num("dp_strength", "Differential-privacy strength", 0.0, 1.0, 0.05, 0.0, "", ""),
            _bool("input_filter", "Input/output filter", False, ""),
            _num("adv_training", "Adversarial training", 0.0, 1.0, 0.05, 0.0, "", ""),
            _num("monitoring_coverage", "Monitoring coverage", 0.0, 1.0, 0.05, 0.3, "", ""),
            _bool("poison_scanning", "Poison scanning", False, ""),
            _bool("untrusted_rag", "Untrusted RAG / web tools", True, ""),
        ],
        "metrics": [
            _m("evasion_risk", "Evasion risk", "", ""),
            _m("extraction_risk", "Extraction risk", "", ""),
            _m("privacy_risk", "Privacy risk", "", ""),
            _m("poison_risk", "Poison risk", "", ""),
            _m("injection_risk", "Injection risk", "", ""),
            _m("overall_risk", "Overall residual risk", "", ""),
        ],
        "presets": [
            {"name": "Startup default", "description": "Public API, weak limits, untrusted RAG",
             "inputs": {"public_api": True, "rate_limit_strength": 0.1, "untrusted_rag": True}},
            {"name": "Hardened inference", "description": "Limits + training + monitoring",
             "inputs": {"public_api": True, "rate_limit_strength": 0.8, "adv_training": 0.7,
                        "monitoring_coverage": 0.9, "poison_scanning": True, "untrusted_rag": False}},
            {"name": "White-box export", "description": "SDK leaks gradients",
             "inputs": {"gradients_exposed": True, "adv_training": 0.1}},
            {"name": "Privacy-first", "description": "Strong DP, private endpoint",
             "inputs": {"public_api": False, "dp_strength": 0.9, "untrusted_rag": False, "input_filter": True}},
        ],
        "teaching_notes": "Controls are complementary. A green team KPI can still leave overall risk red.",
        "predict_prompt": "Which single control drops overall risk most from the startup default?",
        "order_index": 11,
    },
]
