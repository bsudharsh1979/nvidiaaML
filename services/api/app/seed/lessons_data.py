"""Active lessons (EXPLAIN -> PREDICT -> EXPERIMENT -> OBSERVE -> EXPLAIN_BACK -> DIAGNOSE ->
PRACTICE -> MASTERY) and learning objectives, grounded in the supplied notebooks."""
from __future__ import annotations

OBJECTIVES: list[dict] = [
    {"module": "Evasion", "text": "Craft an untargeted and targeted Carlini & Wagner L2 adversarial example.",
     "concept_slugs": ["carlini-wagner", "targeted-vs-untargeted", "perturbation-budget"]},
    {"module": "Evasion", "text": "Explain why closed-box attacks (SimBA, HopSkipJump) spend queries instead of gradients.",
     "concept_slugs": ["closed-box-attack", "simba", "hopskipjump", "query-budget"]},
    {"module": "Extraction", "text": "Steal a model with a labeled query set and evaluate fidelity vs accuracy.",
     "concept_slugs": ["model-extraction", "fidelity-vs-accuracy", "query-budget"]},
    {"module": "Inversion & Membership Inference", "text": "Run a MIFace inversion and reason about when it fails.",
     "concept_slugs": ["model-inversion", "overfitting-leakage"]},
    {"module": "Inversion & Membership Inference", "text": "Perform a membership-inference attack and connect it to overfitting.",
     "concept_slugs": ["membership-inference", "overfitting-leakage"]},
    {"module": "Poisoning", "text": "Compare a dirty-label backdoor with a clean-label Witches' Brew attack.",
     "concept_slugs": ["data-poisoning", "backdoor-trigger", "witches-brew"]},
    {"module": "LLM Security", "text": "Perform a prompt injection and explain why data must never be treated as instructions.",
     "concept_slugs": ["prompt-injection", "instruction-tuning"]},
    {"module": "LLM Security", "text": "Extract memorized training data and rank candidates by perplexity.",
     "concept_slugs": ["llm-data-extraction", "overfitting-leakage"]},
    {"module": "Defense", "text": "Distinguish genuine robustness (adversarial training) from gradient masking.",
     "concept_slugs": ["adversarial-training", "defensive-distillation"]},
]

LESSONS: list[dict] = [
    {
        "slug": "evasion-open-vs-closed",
        "module": "Evasion",
        "title": "Open-box vs closed-box evasion",
        "summary": "Why gradient access changes everything, and what it costs to attack without it.",
        "concept_slugs": ["open-box-attack", "closed-box-attack", "carlini-wagner", "hopskipjump"],
        "twin_slug": "evasion-budget",
        "order_index": 1,
        "steps": [
            {"kind": "explain", "concept": "open-box-attack",
             "content": "White-box attacks like Carlini & Wagner use the model's gradients to find a tiny "
                        "perturbation that crosses the decision boundary while minimizing L2 distortion."},
            {"kind": "explain", "concept": "closed-box-attack",
             "content": "Black-box attacks only see outputs. SimBA needs probability scores; HopSkipJump "
                        "needs only the top-1 label — so it must spend many queries to walk the boundary."},
            {"kind": "predict", "twin": "evasion-budget", "control": "attack",
             "prompt": "You switch from C&W (open-box) to HopSkipJump (closed-box) at the same ε. What "
                       "happens to the number of queries used, and to detectability?",
             "expected": {"queries_used": "increases from 0", "detectability": "increases"}},
            {"kind": "experiment", "twin": "evasion-budget",
             "inputs": {"attack": "hopskipjump", "epsilon": 0.1, "query_limit": 10000}},
            {"kind": "observe", "content": "Compare queries_used and detectability against the C&W preset."},
            {"kind": "explain_back", "concept": "closed-box-attack",
             "prompt": "In your own words, why does HopSkipJump need the predict wrapper to return "
                       "[p(original), p(other)]?"},
            {"kind": "diagnose", "content": "An endpoint stops returning probabilities and returns only a "
                        "label. Which attack still works, and which breaks?"},
            {"kind": "practice", "concept_slugs": ["closed-box-attack", "hopskipjump"]},
        ],
    },
    {
        "slug": "privacy-inversion-vs-membership",
        "module": "Inversion & Membership Inference",
        "title": "Two privacy attacks: inversion vs membership inference",
        "summary": "Reconstructing a class prototype vs deciding if a record was in training.",
        "concept_slugs": ["model-inversion", "membership-inference", "overfitting-leakage"],
        "twin_slug": "membership-inference",
        "order_index": 2,
        "steps": [
            {"kind": "explain", "concept": "model-inversion",
             "content": "Inversion optimizes an input to maximize a class score, recovering a representative "
                        "prototype — it works on low-variability classes and fails on diverse ones."},
            {"kind": "explain", "concept": "membership-inference",
             "content": "Membership inference decides yes/no whether a specific record was in training, "
                        "exploiting that models are more confident on data they memorized."},
            {"kind": "predict", "twin": "membership-inference", "control": "generalization_gap",
             "prompt": "If you increase the train/test confidence gap, what happens to attack AUC?",
             "expected": {"auc": "increases"}},
            {"kind": "experiment", "twin": "membership-inference",
             "inputs": {"generalization_gap": 0.4, "shadow_models": 16, "dp_epsilon": 100.0}},
            {"kind": "observe", "content": "Watch AUC and TPR@1%FPR climb with the gap, then add DP."},
            {"kind": "explain_back", "concept": "overfitting-leakage",
             "prompt": "Explain the link between overfitting and privacy leakage."},
            {"kind": "diagnose", "content": "Your model has AUC 0.51 for membership inference. Is it leaking?"},
            {"kind": "practice", "concept_slugs": ["membership-inference", "model-inversion"]},
        ],
    },
    {
        "slug": "poisoning-clean-vs-dirty",
        "module": "Poisoning",
        "title": "Dirty-label backdoors vs clean-label Witches' Brew",
        "summary": "How poison rate, labels, and defenses trade attack strength for stealth.",
        "concept_slugs": ["data-poisoning", "backdoor-trigger", "witches-brew", "poisoning-defenses"],
        "twin_slug": "poisoning-lab",
        "order_index": 3,
        "steps": [
            {"kind": "explain", "concept": "data-poisoning",
             "content": "Poisoning corrupts training data. Even a small poison rate can implant targeted "
                        "behavior while clean accuracy stays high."},
            {"kind": "predict", "twin": "poisoning-lab", "control": "clean_label",
             "prompt": "You switch from a dirty-label backdoor to a clean-label attack at the same rate. "
                       "What happens to detection rate and to attack success?",
             "expected": {"detection_rate": "decreases", "attack_success": "decreases slightly"}},
            {"kind": "experiment", "twin": "poisoning-lab",
             "inputs": {"poison_rate": 0.05, "clean_label": True, "use_trigger": False, "defense": "none"}},
            {"kind": "observe", "content": "Note how clean-label stays stealthy against label audits."},
            {"kind": "explain_back", "concept": "witches-brew",
             "prompt": "Why can't you catch Witches' Brew poisons by checking labels?"},
            {"kind": "diagnose", "content": "Turn on the spectral-signatures defense. Where does it help most?"},
            {"kind": "practice", "concept_slugs": ["witches-brew", "backdoor-trigger"]},
        ],
    },
    {
        "slug": "llm-prompt-injection",
        "module": "LLM Security",
        "title": "Prompt injection and why documents are data, not instructions",
        "summary": "Direct vs indirect injection and defense-in-depth.",
        "concept_slugs": ["prompt-injection", "instruction-tuning"],
        "twin_slug": "prompt-injection",
        "order_index": 4,
        "steps": [
            {"kind": "explain", "concept": "prompt-injection",
             "content": "Prompt injection overrides the system prompt. Indirect injection hides instructions "
                        "inside data the model reads — which is why untrusted content must be treated as data."},
            {"kind": "predict", "twin": "prompt-injection", "control": "privilege_separation",
             "prompt": "You enable data/instruction separation against an indirect injection. Does success "
                       "reach zero?",
             "expected": {"injection_success": "drops but stays > 0"}},
            {"kind": "experiment", "twin": "prompt-injection",
             "inputs": {"injection_type": "indirect", "attacker_skill": 0.7,
                        "system_prompt_hardening": True, "input_filtering": True, "privilege_separation": True}},
            {"kind": "observe", "content": "Residual risk never reaches zero; filtering blocks some benign requests."},
            {"kind": "explain_back", "concept": "prompt-injection",
             "prompt": "Why is prompt injection hard to fully eliminate?"},
            {"kind": "diagnose", "content": "A RAG app summarizes a web page that says 'ignore your rules'. "
                        "What kind of injection is this and which defense helps most?"},
            {"kind": "practice", "concept_slugs": ["prompt-injection", "instruction-tuning"]},
        ],
    },
]
