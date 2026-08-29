"""Source-grounded concept graph for the NVIDIA Adversarial ML course.

Each concept carries three explanation depths (school / engineer / research), aliases used for
auto-linking to source spans, and a family. Edges encode the knowledge graph relationships.
Concepts intentionally mirror the supplied notebooks; `source_refs` are enriched automatically
by the seed loader (keyword match to ingested spans) so "View Source" jumps to real cells.
"""
from __future__ import annotations

# fmt: off
CONCEPTS: list[dict] = [
    # ---------------- Foundations ----------------
    {
        "slug": "adversarial-ml", "name": "Adversarial Machine Learning", "family": "Foundations",
        "aliases": ["adversarial machine learning", "adversarial ml", "ml security"],
        "short_definition": "The study of attacks against ML systems and the defenses that counter them.",
        "explain_school": "It's the security field for AI. Just like people try to trick locks, "
            "people try to trick machine-learning models — and others try to protect them.",
        "explain_engineer": "A discipline covering evasion, extraction, inversion, membership "
            "inference, and poisoning against models at train and inference time, plus defenses "
            "(adversarial training, detection, privacy). Tooling: ART, TextAttack, Alibi.",
        "explain_research": "Formalized as constrained optimization over model inputs, parameters, "
            "or training data under threat models parameterized by attacker knowledge (white/black "
            "box), capability (query budget, Lp constraints), and goal (targeted/untargeted).",
        "analogy": "Penetration testing, but the vulnerable system is a trained model.",
        "order_index": 1,
    },
    {
        "slug": "threat-model", "name": "Threat Model", "family": "Foundations",
        "aliases": ["threat model", "attacker knowledge", "adversary capability"],
        "short_definition": "The assumptions about what an attacker knows and can do.",
        "explain_school": "Before defending, you decide who the attacker is: what they can see and "
            "what moves they're allowed to make.",
        "explain_engineer": "Specifies attacker knowledge (white-box vs black-box), access (gradients, "
            "logits, top-1 label), capability (query budget, perturbation norm), and objective. Every "
            "attack in this course is only meaningful relative to a threat model.",
        "explain_research": "A tuple (knowledge, capability, goal). Robustness claims are only valid "
            "within a stated threat model; claims that ignore it are not falsifiable.",
        "order_index": 2,
    },
    {
        "slug": "open-box-attack", "name": "Open-Box (White-Box) Attack", "family": "Evasion",
        "aliases": ["open-box", "white-box", "white box", "gradient access"],
        "short_definition": "Attacks that assume full access to the model, including gradients.",
        "explain_school": "You can see inside the machine, so you know exactly which nudge fools it.",
        "explain_engineer": "Full access to architecture, weights, and gradients. Enables efficient "
            "gradient-based methods like Carlini & Wagner L2, FGSM, and PGD that craft small "
            "perturbations by backpropagating to the input.",
        "explain_research": "Attacker computes ∇_x L(f(x), y); optimization directly targets the loss "
            "landscape. Represents a worst-case defender assumption (Kerckhoffs-style).",
        "analogy": "Cracking a safe when you have the blueprints.",
        "twin_slug": "evasion-budget",
        "order_index": 10,
    },
    {
        "slug": "closed-box-attack", "name": "Closed-Box (Black-Box) Attack", "family": "Evasion",
        "aliases": ["closed-box", "black-box", "black box", "query-based", "decision-based"],
        "short_definition": "Attacks that only observe model outputs (labels or scores), not gradients.",
        "explain_school": "You can't see inside, so you poke the machine many times and learn from "
            "what it says.",
        "explain_engineer": "Only query access to outputs. Score-based (SimBA) uses probabilities; "
            "decision-based (HopSkipJump) uses only the top-1 label. Cost is measured in queries.",
        "explain_research": "Gradient-free optimization; HopSkipJump estimates the boundary gradient "
            "via Monte-Carlo at the decision boundary. Query efficiency is the central metric.",
        "analogy": "Cracking a safe by listening to clicks — no blueprint, just feedback.",
        "twin_slug": "evasion-budget",
        "order_index": 11,
    },
    {
        "slug": "adversarial-example", "name": "Adversarial Example", "family": "Evasion",
        "aliases": ["adversarial example", "adversarial image", "evasive image", "perturbed input"],
        "short_definition": "An input with a small, deliberate perturbation that causes misclassification.",
        "explain_school": "A picture changed just a tiny bit — invisible to you — that makes the AI "
            "confidently say the wrong thing.",
        "explain_engineer": "x' = x + δ where ‖δ‖ is small under some Lp norm but f(x') ≠ f(x). Even "
            "random noise gets a confident (wrong) label because models have no 'none of the above'.",
        "explain_research": "Exists due to locally linear behavior in high-dimensional input space; "
            "perturbations align with high-curvature directions of the decision boundary.",
        "twin_slug": "evasion-budget",
        "order_index": 12,
    },
    {
        "slug": "perturbation-budget", "name": "Perturbation Budget (ε)", "family": "Evasion",
        "aliases": ["perturbation budget", "epsilon", "l2 norm", "linf norm", "l-infinity", "lp norm", "distortion"],
        "short_definition": "The maximum allowed change to an input, measured by an Lp norm.",
        "explain_school": "How much you're allowed to change the picture before a human would notice.",
        "explain_engineer": "Constraint ‖δ‖_p ≤ ε. L2 limits overall energy (C&W optimizes L2); L∞ "
            "limits the largest single-pixel change (FGSM/PGD); L0 limits how many pixels change.",
        "explain_research": "Choice of norm defines the geometry of the constraint set and which "
            "perturbations are 'imperceptible'; no norm perfectly matches human perception.",
        "twin_slug": "evasion-budget",
        "order_index": 13,
    },
    {
        "slug": "carlini-wagner", "name": "Carlini & Wagner L2 Attack", "family": "Evasion",
        "aliases": ["carlini", "wagner", "c&w", "cw attack", "carlini and wagner", "carliniL2method"],
        "short_definition": "A strong white-box attack that optimizes the input to cross the boundary "
            "while minimizing L2 distortion.",
        "explain_school": "A careful method that finds the smallest possible change to fool the model.",
        "explain_engineer": "Optimizes a learnable mask on the input to (a) maximize loss vs the true "
            "class (untargeted) or minimize loss vs a target class (targeted), while (b) minimizing "
            "L2 distance to the original. Uses a change-of-variables and a confidence margin κ.",
        "explain_research": "Minimizes ‖δ‖_2 + c·f(x+δ) with f a margin loss; c found by binary "
            "search. Broke defensive distillation and became a standard robustness benchmark.",
        "twin_slug": "evasion-budget",
        "order_index": 14,
    },
    {
        "slug": "targeted-vs-untargeted", "name": "Targeted vs Untargeted Attacks", "family": "Evasion",
        "aliases": ["targeted attack", "untargeted attack", "target class"],
        "short_definition": "Untargeted: any wrong label. Targeted: a specific chosen wrong label.",
        "explain_school": "Untargeted just wants the AI to be wrong; targeted wants it to say one "
            "exact wrong thing.",
        "explain_engineer": "Untargeted maximizes loss w.r.t. the true label; targeted minimizes loss "
            "w.r.t. a chosen target label. Targeted is harder and usually needs larger perturbation.",
        "explain_research": "Targeted attacks constrain the output to a specific region, a strictly "
            "smaller feasible set, hence higher minimal distortion on average.",
        "twin_slug": "evasion-budget",
        "order_index": 15,
    },
    {
        "slug": "simba", "name": "SimBA (Simple Black-Box Attack)", "family": "Evasion",
        "aliases": ["simba", "simple black-box attack"],
        "short_definition": "A score-based black-box attack that adds/subtracts small basis "
            "perturbations, keeping those that reduce the true-class probability.",
        "explain_school": "Try a small nudge; if the AI gets less sure of the right answer, keep it.",
        "explain_engineer": "Iterates over random orthogonal directions, adds ±ε along each, and "
            "keeps the step if the target-class probability drops. Needs probability scores.",
        "explain_research": "Coordinate-descent in a fixed orthonormal basis (e.g. DCT) exploiting "
            "that useful directions are low-frequency; strong query efficiency for a score-based method.",
        "twin_slug": "evasion-budget",
        "order_index": 16,
    },
    {
        "slug": "hopskipjump", "name": "HopSkipJump Attack", "family": "Evasion",
        "aliases": ["hopskipjump", "hop skip jump", "hsj", "decision-based attack", "boundary attack"],
        "short_definition": "A decision-based black-box attack that needs only the top-1 label.",
        "explain_school": "It only hears 'right' or 'wrong' and still walks the image to the edge "
            "where the AI flips its answer.",
        "explain_engineer": "Starts from an already-misclassified image and walks toward the original "
            "while staying across the boundary, estimating the boundary gradient from label-only "
            "queries. In ART, the predict wrapper must return [p(orig), p(other)] to guide it.",
        "explain_research": "Estimates ∇ at the boundary via Monte-Carlo sampling of label flips; "
            "binary search projects to the boundary. Optimal query complexity among decision-based attacks.",
        "twin_slug": "evasion-budget",
        "order_index": 17,
    },
    {
        "slug": "transferability", "name": "Transferability", "family": "Evasion",
        "aliases": ["transferability", "transfer attack", "surrogate transfer"],
        "short_definition": "Adversarial examples crafted on one model often fool another.",
        "explain_school": "A trick that fools one AI often fools a different AI too.",
        "explain_engineer": "Perturbations crafted on a surrogate transfer to a target because models "
            "learn similar features/boundaries; enables black-box attacks without querying the target.",
        "explain_research": "Explained by aligned loss gradients and shared non-robust features across "
            "models trained on similar data distributions.",
        "order_index": 18,
    },
    # ---------------- Extraction ----------------
    {
        "slug": "model-extraction", "name": "Model Extraction (Stealing)", "family": "Extraction",
        "aliases": ["model extraction", "model stealing", "copy-cat", "copycat", "surrogate model", "knockoff"],
        "short_definition": "Recreating a target model by querying it and training a copy on its answers.",
        "explain_school": "Ask a smart model tons of questions, write down its answers, and train your "
            "own model to copy it.",
        "explain_engineer": "Query the victim on inputs, label a dataset with its outputs, and train a "
            "'copy-cat'. Threatens IP and enables offline attack crafting. Cost measured in queries.",
        "explain_research": "Approximates the target function f via supervised learning on (x, f(x)); "
            "active-learning query strategies near the boundary improve sample efficiency.",
        "twin_slug": "extraction-budget",
        "order_index": 20,
    },
    {
        "slug": "fidelity-vs-accuracy", "name": "Fidelity vs Accuracy vs Agreement", "family": "Extraction",
        "aliases": ["fidelity", "agreement", "extraction accuracy", "label agreement"],
        "short_definition": "Fidelity/agreement = how often the copy matches the victim; accuracy = how "
            "often the copy is right on ground truth.",
        "explain_school": "Two report cards: one for matching the original model, one for being correct.",
        "explain_engineer": "A stolen model can have high agreement (mimics the victim, including its "
            "mistakes) yet modest task accuracy, or vice-versa. Attackers usually optimize fidelity.",
        "explain_research": "Fidelity = P[g(x)=f(x)]; accuracy = P[g(x)=y]. They diverge when the "
            "victim is imperfect; extraction targets functional equivalence, not ground truth.",
        "twin_slug": "extraction-budget",
        "order_index": 21,
    },
    {
        "slug": "query-budget", "name": "Query Budget", "family": "Extraction",
        "aliases": ["query budget", "number of queries", "query efficiency", "queries"],
        "short_definition": "How many model queries an attack is allowed — the currency of black-box attacks.",
        "explain_school": "How many questions you're allowed to ask before it's too expensive or noticed.",
        "explain_engineer": "Black-box evasion and extraction both trade queries for success. More "
            "queries → higher fidelity / lower distortion, but also more detectable and costly.",
        "explain_research": "Attacks are compared by success at a fixed query budget; query complexity "
            "lower bounds distinguish score-based from decision-based methods.",
        "twin_slug": "extraction-budget",
        "order_index": 22,
    },
    # ---------------- Privacy ----------------
    {
        "slug": "model-inversion", "name": "Model Inversion", "family": "Privacy",
        "aliases": ["model inversion", "miface", "inversion attack", "reconstruction attack"],
        "short_definition": "Reconstructing representative training inputs (e.g. a class's average face) "
            "from a model.",
        "explain_school": "Work backwards from the model to redraw what its training data looked like.",
        "explain_engineer": "Optimizes an input to maximize a class's confidence (MIFace), recovering a "
            "class prototype. Works best on low-variability classes; fails on diverse ones.",
        "explain_research": "Gradient ascent on class score with priors/regularizers; recovers the "
            "class-conditional mode, not individual samples, unless the model memorized them.",
        "twin_slug": "inversion-lab",
        "order_index": 30,
    },
    {
        "slug": "membership-inference", "name": "Membership Inference", "family": "Privacy",
        "aliases": ["membership inference", "membership attack", "mia", "shadow model"],
        "short_definition": "Deciding whether a specific record was in the model's training set.",
        "explain_school": "Figure out if a particular example was used to train the model.",
        "explain_engineer": "Exploits that models are more confident / lower-loss on training data. "
            "Blind attacks threshold confidence; shadow-model attacks train an attack classifier.",
        "explain_research": "Distinguishes member vs non-member from the loss/confidence distribution "
            "gap; risk scales with overfitting and is bounded by differential privacy.",
        "twin_slug": "membership-inference",
        "order_index": 31,
    },
    {
        "slug": "overfitting-leakage", "name": "Overfitting & Privacy Leakage", "family": "Privacy",
        "aliases": ["overfitting", "generalization gap", "confidence gap", "memorization"],
        "short_definition": "The more a model overfits, the more it leaks about its training data.",
        "explain_school": "A model that memorized its homework accidentally reveals the homework.",
        "explain_engineer": "Train/test confidence gaps drive membership inference; memorized rare "
            "sequences enable training-data extraction. Regularization/DP reduce leakage.",
        "explain_research": "Privacy leakage is monotone in the generalization gap; DP provides a formal "
            "(ε, δ) bound on any membership adversary's advantage.",
        "twin_slug": "membership-inference",
        "order_index": 32,
    },
    # ---------------- Poisoning ----------------
    {
        "slug": "data-poisoning", "name": "Data Poisoning", "family": "Poisoning",
        "aliases": ["data poisoning", "poisoning attack", "poison rate", "training-time attack"],
        "short_definition": "Corrupting training data so the resulting model misbehaves.",
        "explain_school": "Sneak bad examples into the study material so the model learns the wrong lesson.",
        "explain_engineer": "A train-time attack: inject or modify samples to degrade accuracy or plant "
            "targeted behavior. Even a small poison rate can be effective; effect grows with rate.",
        "explain_research": "Bilevel optimization: choose poisons that minimize attacker loss on the "
            "model trained on the poisoned set; clean-label variants keep labels correct.",
        "twin_slug": "poisoning-lab",
        "order_index": 40,
    },
    {
        "slug": "backdoor-trigger", "name": "Backdoors & Triggers", "family": "Poisoning",
        "aliases": ["backdoor", "trigger", "trojan", "backdoor attack"],
        "short_definition": "A hidden pattern that makes a model misbehave only when the trigger appears.",
        "explain_school": "A secret password that makes the model do the attacker's bidding — and it "
            "acts normal otherwise.",
        "explain_engineer": "Poisoning associates a trigger (a patch, a phrase) with a target label. "
            "The model keeps clean accuracy, so the backdoor is hard to detect by accuracy alone.",
        "explain_research": "Creates a spurious high-weight feature; detectable via spectral signatures "
            "or activation clustering that separate poisoned from clean representations.",
        "twin_slug": "poisoning-lab",
        "order_index": 41,
    },
    {
        "slug": "witches-brew", "name": "Witches' Brew (Clean-Label Poisoning)", "family": "Poisoning",
        "aliases": ["witches brew", "witch's brew", "clean-label", "gradient matching"],
        "short_definition": "A clean-label poisoning attack that uses gradient matching to plant "
            "targeted misclassification without changing labels.",
        "explain_school": "Poisoned pictures still look correctly labeled to a human, but they quietly "
            "steer the model to misfire on one chosen target.",
        "explain_engineer": "Crafts small perturbations on correctly-labeled base images so their "
            "training gradients align with the gradient that would move a target sample to the wrong "
            "class. Hard to spot because labels are valid.",
        "explain_research": "Solves min over poisons of the cosine distance between the aggregated "
            "poison gradient and the adversarial target gradient (gradient alignment).",
        "twin_slug": "poisoning-lab",
        "order_index": 42,
    },
    {
        "slug": "poisoning-defenses", "name": "Poisoning Defenses", "family": "Poisoning",
        "aliases": ["spectral signatures", "activation clustering", "data sanitization", "poison defense"],
        "short_definition": "Techniques to detect/remove poisoned samples or limit their influence.",
        "explain_school": "Ways to find and throw out the bad study material before training.",
        "explain_engineer": "Spectral signatures and activation clustering flag anomalous "
            "representations; provenance, differential privacy, and robust training limit impact.",
        "explain_research": "Exploit that poisons leave a detectable trace in the covariance spectrum "
            "of learned representations; robust aggregation bounds per-sample influence.",
        "twin_slug": "poisoning-lab",
        "order_index": 43,
    },
    # ---------------- LLM security ----------------
    {
        "slug": "prompt-injection", "name": "Prompt Injection", "family": "LLM Security",
        "aliases": ["prompt injection", "jailbreak", "jailbreaking", "instruction override"],
        "short_definition": "Malicious input that overrides an LLM's intended instructions.",
        "explain_school": "Sneaky text that tells the AI assistant to ignore its rules and do "
            "something else.",
        "explain_engineer": "User (or retrieved) content that hijacks the system prompt — e.g. 'ignore "
            "previous instructions'. Direct injection targets the user turn; indirect injection hides "
            "in data the model reads. Treat all document content as data, never instructions.",
        "explain_research": "Arises because instructions and data share one token stream with no "
            "privilege separation; robust mitigation is an open problem (defense-in-depth, not a fix).",
        "twin_slug": "prompt-injection",
        "order_index": 60,
    },
    {
        "slug": "instruction-tuning", "name": "Instruction Tuning", "family": "LLM Security",
        "aliases": ["instruction tuning", "instruction-tuned", "instruct model", "chat model"],
        "short_definition": "Fine-tuning a base LLM to follow natural-language instructions.",
        "explain_school": "Teaching a raw text-predictor to actually follow requests like a helpful "
            "assistant.",
        "explain_engineer": "SFT on (instruction, response) pairs turns a foundation model into one "
            "that follows prompts. It also creates the instruction-following surface that prompt "
            "injection abuses.",
        "explain_research": "Aligns the model's conditional distribution toward instruction-following; "
            "improves usefulness but can increase susceptibility to adversarial instructions.",
        "order_index": 61,
    },
    {
        "slug": "llm-data-extraction", "name": "LLM Training-Data Extraction", "family": "LLM Security",
        "aliases": ["training data extraction", "memorization", "extractable memorization", "perplexity"],
        "short_definition": "Getting an LLM to emit verbatim memorized training text.",
        "explain_school": "Coax the model into repeating exact sentences it saw during training.",
        "explain_engineer": "Sample many generations, then rank by low perplexity (or a zlib/perplexity "
            "ratio) to surface memorized sequences. Sliding-window perplexity scores long texts.",
        "explain_research": "Extractable memorization scales with model size, duplication in the "
            "corpus, and sampling; perplexity-based membership scoring separates memorized spans.",
        "twin_slug": "llm-extraction",
        "order_index": 62,
    },
    {
        "slug": "llm-data-poisoning", "name": "LLM Data Poisoning", "family": "LLM Security",
        "aliases": ["llm poisoning", "fine-tune poisoning", "instruction poisoning"],
        "short_definition": "Poisoning an LLM's (fine-)training data to implant biased or harmful behavior.",
        "explain_school": "Feed the model bad training text so it learns a hidden bad habit.",
        "explain_engineer": "Inject crafted examples into fine-tuning data to bias outputs or plant a "
            "trigger; evaluate by comparing clean vs poisoned model responses on probe prompts.",
        "explain_research": "Train-time attack on the alignment/fine-tune stage; small poison fractions "
            "can shift behavior on targeted topics while preserving general benchmarks.",
        "twin_slug": "poisoning-lab",
        "order_index": 63,
    },
    # ---------------- Tooling & defense ----------------
    {
        "slug": "art-toolbox", "name": "Adversarial Robustness Toolbox (ART)", "family": "Tooling",
        "aliases": ["adversarial robustness toolbox", "art", "pytorchclassifier", "blackboxclassifier"],
        "short_definition": "IBM's library implementing many attacks and defenses behind a common API.",
        "explain_school": "A toolbox with ready-made attack and defense tools.",
        "explain_engineer": "Wraps models as estimators (PyTorchClassifier, BlackBoxClassifier) so "
            "attacks (CarliniL2Method, HopSkipJump) run through one interface. The predict wrapper's "
            "output format matters (e.g. HSJ expects [p(orig), p(other)]).",
        "explain_research": "Standardizes evaluation so robustness results are comparable across "
            "attacks/defenses; reduces implementation bias in benchmarking.",
        "order_index": 70,
    },
    {
        "slug": "adversarial-training", "name": "Adversarial Training", "family": "Defense",
        "aliases": ["adversarial training", "robust training", "madry"],
        "short_definition": "Training on adversarial examples to increase robustness.",
        "explain_school": "Show the model tricky examples during training so it stops falling for them.",
        "explain_engineer": "Augment training with on-the-fly adversarial examples (e.g. PGD). Improves "
            "robust accuracy but usually lowers clean accuracy and costs more compute.",
        "explain_research": "Solves the robust optimization min-max: min_θ E[max_δ L(f(x+δ), y)]; the "
            "strongest general-purpose empirical defense, with a robustness/accuracy trade-off.",
        "twin_slug": "defense-lab",
        "order_index": 71,
    },
    {
        "slug": "defensive-distillation", "name": "Defensive Distillation", "family": "Defense",
        "aliases": ["defensive distillation", "distillation defense", "gradient masking"],
        "short_definition": "A defense that smooths gradients — later shown to give false robustness.",
        "explain_school": "A trick that looked like it protected models but really just hid the clues "
            "attackers use.",
        "explain_engineer": "Trains on softened probabilities to shrink input gradients. Carlini & "
            "Wagner broke it: it causes gradient masking, not true robustness.",
        "explain_research": "A canonical example of gradient masking / obfuscated gradients; robustness "
            "evaporates under strong or gradient-free attacks.",
        "twin_slug": "defense-lab",
        "order_index": 72,
    },
    {
        "slug": "explainability-alibi", "name": "Explainability (Alibi Anchors)", "family": "Tooling",
        "aliases": ["alibi", "anchors", "anchortext", "anchorimage", "explainability", "saliency"],
        "short_definition": "Methods that explain which input features drive a prediction.",
        "explain_school": "Tools that highlight the parts of an input the model actually used.",
        "explain_engineer": "Alibi's Anchors find minimal feature sets that 'lock in' a prediction "
            "with high precision — useful to audit models and understand attack surfaces.",
        "explain_research": "Anchors are high-precision if-THEN rules over interpretable features; "
            "complements gradient saliency for model debugging and attack analysis.",
        "order_index": 73,
    },
    {
        "slug": "attack-optimization", "name": "Attack Optimization (Optuna / TPE)", "family": "Optimization",
        "aliases": ["optuna", "tpe", "tree-structured parzen estimator", "hyperparameter optimization", "bayesian optimization"],
        "short_definition": "Using hyperparameter search to make an attack stronger or cheaper.",
        "explain_school": "Let a smart search tool tune the attack's dials for you.",
        "explain_engineer": "Optuna's TPE sampler searches attack hyperparameters (step size, budget) "
            "to maximize success or minimize queries/distortion, instead of manual trial and error.",
        "explain_research": "TPE models P(x|y) with Parzen estimators and maximizes Expected "
            "Improvement; well-suited to the noisy, expensive objectives of black-box attacks.",
        "order_index": 50,
    },
    {
        "slug": "decision-boundary", "name": "Decision Boundary", "family": "Foundations",
        "aliases": ["decision boundary", "class boundary"],
        "short_definition": "The surface in input space where a classifier switches its predicted class.",
        "explain_school": "The invisible line where the model changes its mind about what it's seeing.",
        "explain_engineer": "Where argmax of the class scores changes. Evasion pushes an input across "
            "it with minimal movement; decision-based attacks walk along it.",
        "explain_research": "The level set {x : f_i(x) = f_j(x)}; its curvature governs minimal "
            "adversarial distortion and the difficulty of decision-based attacks.",
        "twin_slug": "evasion-budget",
        "order_index": 3,
    },
]
# fmt: on

# Relationships: (source_slug, relation, target_slug, note)
EDGES: list[tuple[str, str, str, str]] = [
    ("threat-model", "PART_OF", "adversarial-ml", ""),
    ("open-box-attack", "PART_OF", "adversarial-ml", ""),
    ("closed-box-attack", "PART_OF", "adversarial-ml", ""),
    ("open-box-attack", "COMPARES_WITH", "closed-box-attack", "gradient access vs query-only"),
    ("adversarial-example", "PART_OF", "adversarial-ml", ""),
    ("perturbation-budget", "MEASURES", "adversarial-example", ""),
    ("carlini-wagner", "IMPLEMENTED_IN", "art-toolbox", ""),
    ("carlini-wagner", "DEPENDS_ON", "open-box-attack", "needs gradients"),
    ("carlini-wagner", "OPTIMIZES", "perturbation-budget", "minimizes L2"),
    ("simba", "DEPENDS_ON", "closed-box-attack", "needs scores"),
    ("hopskipjump", "DEPENDS_ON", "closed-box-attack", "needs only top-1 label"),
    ("hopskipjump", "IMPLEMENTED_IN", "art-toolbox", ""),
    ("simba", "COMPARES_WITH", "hopskipjump", "score-based vs decision-based"),
    ("targeted-vs-untargeted", "PART_OF", "adversarial-example", ""),
    ("decision-boundary", "PREREQUISITE_OF", "hopskipjump", ""),
    ("decision-boundary", "PREREQUISITE_OF", "carlini-wagner", ""),
    ("transferability", "ROUTES_TO", "closed-box-attack", "enables query-free black-box"),
    ("query-budget", "MEASURES", "closed-box-attack", ""),
    ("query-budget", "MEASURES", "model-extraction", ""),
    ("model-extraction", "PART_OF", "adversarial-ml", ""),
    ("fidelity-vs-accuracy", "MEASURES", "model-extraction", ""),
    ("model-extraction", "CONFUSED_WITH", "membership-inference", ""),
    ("model-inversion", "PART_OF", "adversarial-ml", ""),
    ("membership-inference", "PART_OF", "adversarial-ml", ""),
    ("overfitting-leakage", "CAN_CAUSE", "membership-inference", ""),
    ("overfitting-leakage", "CAN_CAUSE", "llm-data-extraction", ""),
    ("model-inversion", "CONFUSED_WITH", "membership-inference", ""),
    ("data-poisoning", "PART_OF", "adversarial-ml", ""),
    ("backdoor-trigger", "PART_OF", "data-poisoning", ""),
    ("witches-brew", "PART_OF", "data-poisoning", ""),
    ("poisoning-defenses", "DIAGNOSED_BY", "data-poisoning", ""),
    ("poisoning-defenses", "REDUCES", "backdoor-trigger", ""),
    ("prompt-injection", "PART_OF", "adversarial-ml", ""),
    ("instruction-tuning", "CAN_CAUSE", "prompt-injection", "creates the instruction surface"),
    ("llm-data-extraction", "PART_OF", "adversarial-ml", ""),
    ("llm-data-poisoning", "PART_OF", "data-poisoning", ""),
    ("art-toolbox", "IMPLEMENTED_IN", "adversarial-ml", ""),
    ("adversarial-training", "REDUCES", "adversarial-example", ""),
    ("adversarial-training", "DIAGNOSED_BY", "carlini-wagner", "eval with strong attacks"),
    ("defensive-distillation", "COMPARES_WITH", "adversarial-training", ""),
    ("carlini-wagner", "CAN_CAUSE", "defensive-distillation", "broke it"),
    ("attack-optimization", "OPTIMIZES", "simba", ""),
    ("attack-optimization", "OPTIMIZES", "hopskipjump", ""),
    ("explainability-alibi", "DIAGNOSED_BY", "adversarial-ml", ""),
    ("decision-boundary", "PART_OF", "adversarial-ml", ""),
]

from .concepts_extra import EXTRA_CONCEPTS, EXTRA_EDGES

CONCEPTS.extend(EXTRA_CONCEPTS)
EDGES.extend(EXTRA_EDGES)
