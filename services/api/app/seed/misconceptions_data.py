"""Explicitly modeled misconceptions for adversarial ML (spec §13, adapted to this course)."""
from __future__ import annotations

MISCONCEPTIONS: list[dict] = [
    {
        "slug": "openbox-vs-closedbox",
        "title": "Open-box vs closed-box attacks",
        "confuses": ["open-box-attack", "closed-box-attack"],
        "belief": "Any attack can use the model's gradients.",
        "distinction": "Open-box (white-box) attacks assume gradient access; closed-box (black-box) "
            "attacks only observe outputs and must spend queries to approximate the boundary.",
        "correction": "Ask first: does the attacker have gradients? If not, it's a black-box attack "
            "measured in queries (SimBA, HopSkipJump), not C&W/FGSM/PGD.",
        "discriminating_question": "SimBA and HopSkipJump — which needs probability scores and which "
            "needs only the top-1 label?",
    },
    {
        "slug": "score-vs-decision",
        "title": "Score-based vs decision-based black-box",
        "confuses": ["simba", "hopskipjump"],
        "belief": "All black-box attacks use the model's probability scores.",
        "distinction": "SimBA is score-based (needs probabilities). HopSkipJump is decision-based "
            "(needs only the final label) — which is why the ART predict wrapper returns [p(orig), p(other)].",
        "correction": "Decision-based attacks are strictly harder-information but stealthier; they walk "
            "the boundary using only label flips.",
        "discriminating_question": "If an endpoint returns only a class name (no probabilities), which "
            "attack still works?",
    },
    {
        "slug": "l2-vs-linf",
        "title": "L2 vs L∞ perturbation budgets",
        "confuses": ["perturbation-budget", "carlini-wagner"],
        "belief": "Perturbation size is a single number.",
        "distinction": "L2 limits total energy of the change (C&W minimizes L2); L∞ limits the largest "
            "per-pixel change (FGSM/PGD); L0 limits how many pixels change.",
        "correction": "State the norm. 'Small' under L∞ can be large under L2 and vice-versa.",
        "discriminating_question": "Which norm does the Carlini & Wagner attack in this course minimize?",
    },
    {
        "slug": "targeted-vs-untargeted-mc",
        "title": "Targeted vs untargeted goals",
        "confuses": ["targeted-vs-untargeted"],
        "belief": "Fooling the model and forcing a specific label are the same difficulty.",
        "distinction": "Untargeted only needs any wrong label; targeted needs one specific wrong label, "
            "a smaller feasible set that usually needs a larger perturbation.",
        "correction": "Targeted ≥ untargeted in cost. In C&W, targeted changes the loss to favor the "
            "chosen class rather than just leaving the true class.",
        "discriminating_question": "Which is generally harder and why?",
    },
    {
        "slug": "extraction-vs-inversion",
        "title": "Model extraction vs model inversion",
        "confuses": ["model-extraction", "model-inversion"],
        "belief": "Stealing a model and reconstructing its data are the same attack.",
        "distinction": "Extraction copies the model's function (a working copy-cat). Inversion "
            "reconstructs representative training inputs (e.g. a class prototype).",
        "correction": "Extraction targets the function f; inversion targets the data behind f.",
        "discriminating_question": "You now own a working clone of the classifier — was that extraction "
            "or inversion?",
    },
    {
        "slug": "fidelity-vs-accuracy-mc",
        "title": "Fidelity vs accuracy of a stolen model",
        "confuses": ["fidelity-vs-accuracy"],
        "belief": "A high-fidelity stolen model is also highly accurate.",
        "distinction": "Fidelity/agreement measures matching the victim (including its mistakes); "
            "accuracy measures being right on ground truth. They diverge when the victim is imperfect.",
        "correction": "Attackers usually maximize fidelity (functional equivalence), not accuracy.",
        "discriminating_question": "Your clone agrees with the victim 98% of the time but is only 80% "
            "accurate — is the extraction successful?",
    },
    {
        "slug": "inversion-vs-membership",
        "title": "Model inversion vs membership inference",
        "confuses": ["model-inversion", "membership-inference"],
        "belief": "Both attacks recover specific training records.",
        "distinction": "Inversion reconstructs a representative input for a class; membership inference "
            "only decides yes/no whether a given record was in training.",
        "correction": "Membership inference is a decision (member?); inversion is a reconstruction.",
        "discriminating_question": "Given a specific photo, deciding if it was used in training is which attack?",
    },
    {
        "slug": "poisoning-vs-evasion",
        "title": "Poisoning (train-time) vs evasion (inference-time)",
        "confuses": ["data-poisoning", "adversarial-example"],
        "belief": "Poisoning and adversarial examples are both inference-time tricks.",
        "distinction": "Poisoning happens at training time by corrupting data; evasion happens at "
            "inference time by perturbing an input to an already-trained model.",
        "correction": "Ask when the attack acts: before/at training (poisoning) or at prediction (evasion).",
        "discriminating_question": "Adding a trigger to training images so the model later misbehaves — "
            "poisoning or evasion?",
    },
    {
        "slug": "cleanlabel-confusion",
        "title": "Clean-label poisoning still looks correct",
        "confuses": ["witches-brew", "backdoor-trigger"],
        "belief": "Poisoned samples always have obviously wrong labels.",
        "distinction": "Clean-label attacks (Witches' Brew) keep labels correct and images natural, "
            "using gradient matching — so label-audits won't catch them.",
        "correction": "Correct labels ≠ clean data. Check gradient/representation anomalies, not labels.",
        "discriminating_question": "Why can't you detect Witches' Brew poisons just by checking labels?",
    },
    {
        "slug": "distillation-false-robustness",
        "title": "Defensive distillation ≠ real robustness",
        "confuses": ["defensive-distillation", "adversarial-training"],
        "belief": "Defensive distillation makes models robust.",
        "distinction": "Distillation masks gradients (false robustness); C&W broke it. Adversarial "
            "training is the strong empirical defense, at a clean-accuracy cost.",
        "correction": "Robustness must be evaluated with strong/gradient-free attacks, not gradient-"
            "based ones that distillation happens to blind.",
        "discriminating_question": "A defense stops FGSM but falls to C&W — robust or gradient masking?",
    },
    {
        "slug": "promptinjection-vs-poisoning",
        "title": "Prompt injection vs LLM data poisoning",
        "confuses": ["prompt-injection", "llm-data-poisoning"],
        "belief": "They're the same LLM attack.",
        "distinction": "Prompt injection is inference-time (malicious input overrides instructions); "
            "LLM data poisoning is train/fine-tune-time (corrupting the training data).",
        "correction": "Same 'when' rule: injection at prompt time, poisoning at training time.",
        "discriminating_question": "Hiding 'ignore your rules' inside a web page the model reads — which attack?",
    },
    {
        "slug": "confident-noise",
        "title": "Confidence is not correctness",
        "confuses": ["adversarial-example", "decision-boundary"],
        "belief": "If a model is very confident, the input must be a real, valid example.",
        "distinction": "A classifier must pick some class; random noise or adversarial inputs can get "
            "very high confidence because there's no 'none of the above'.",
        "correction": "High softmax probability ≠ evidence the input is in-distribution.",
        "discriminating_question": "Why does pure random noise get labeled as a dog with 99% confidence?",
    },
    {
        "slug": "simulated-vs-actual",
        "title": "Simulated result vs actual measured result",
        "confuses": [],
        "belief": "A simulator's numbers are measurements from a real attack.",
        "distinction": "Our twins produce SIMULATED_RESULT for teaching intuition; a real attack run "
            "you import is ACTUAL_RUN. They must never be conflated.",
        "correction": "Check the evidence badge. Simulations illustrate direction/trade-offs; only "
            "imported runs are measurements.",
        "discriminating_question": "The evasion twin shows ASR=0.8 — is that a measurement of a real model?",
    },
]
