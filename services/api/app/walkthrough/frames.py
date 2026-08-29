"""Curated lecture frames per notebook. Fallback frames cover every remaining notebook.

Simple model = hand-written plain-words lecture with everyday analogies.
Expert model = research-grade system explanation.
stage_crux = one line per section for flagship notebooks.
"""

from __future__ import annotations

# Shared business stakes used by insights + the big-idea hook.
BUSINESS = {
    "evasion": "If a model can be nudged into a wrong class, every camera, scanner, and content filter that trusts it can be bypassed without breaking in.",
    "extraction": "If an API answers too freely, a competitor can steal a working copy-cat for a fraction of your training cost.",
    "privacy": "Overfit models leak whether a person was in the training set, and sometimes a recognizable prototype of a class.",
    "poisoning": "If you cannot trust the training set, you cannot trust any metric you report after launch.",
    "llm": "Language models follow instructions in the same stream as data, so a document can become an attacker.",
    "opt": "Attackers do not hand-tune forever — they search. A better search is a stronger attack at the same budget.",
    "assess": "The assessment is a threat-model exam: can you pick the right attack for the access you actually have?",
}


def _base(family: str, title: str, concepts: list[str], simple: str, expert: str, plan: str, one: str, crux: dict | None = None) -> dict:
    return {
        "title": title,
        "family": family,
        "business_impact": BUSINESS[family],
        "concept_slugs": concepts,
        "big_idea_hook": simple.split(".")[0] + ".",
        "big_idea_stake": BUSINESS[family],
        "simple_model": simple,
        "expert_model": expert,
        "game_plan": plan,
        "one_thing": one,
        "stage_crux": crux or {},
    }


FLAGSHIP: dict[str, dict] = {
    "1_evasion-open-box.ipynb": _base(
        "evasion",
        "Open-box evasion",
        ["open-box-attack", "carlini-wagner", "adversarial-example", "perturbation-budget", "targeted-vs-untargeted"],
        "Think of a night guard who looks at photos. You are allowed to move a few grains of sand on the photo. "
        "Because you can see the guard's notes (the gradients), you know exactly which grains to move. "
        "Carlini and Wagner is the careful version of that: it looks for the smallest total shove that makes "
        "the guard shout the wrong name. Random noise is the slapdash version — sometimes the guard is still "
        "loudly sure, even when the photo is garbage, because the guard has no 'I don't know' button. "
        "Targeted means you do not just want any wrong name, you want a specific one, which is a tighter trick.",
        "Open-box evasion assumes ∇_x L(f(x), y) is available. Untargeted C&W minimizes an L2 penalty plus a "
        "margin term that drives the true-class logit below others; targeted C&W reverses the margin toward a "
        "chosen class. Random noise demonstrates that softmax never rejects: confidence is not correctness. "
        "The lab's mask-plus-optimizer loop is projected gradient descent on a constrained perturbation.",
        "First load the model without changing it. Then watch random noise fail as a serious attack but succeed "
        "as a confidence trap. Then build untargeted C&W (mask, optimizer, loss, solve). Then retarget the loss.",
        "If you can see the slope, you do not need a thousand questions — you need a small, well-aimed shove.",
        {
            "learning objectives": "You will craft an open-box adversarial image, not just read a definition.",
            "evasion": "Evasion is test-time: the model is already trained; you only change the input.",
            "introduction": "The threat model is white-box: weights and gradients are on the table.",
            "imports and model loading": "The model is a given. Do not retrain it; attack the input.",
            "evasion with random noise": "Noise can be classified confidently. Confidence is not a safety signal.",
            "untargeted carlini and wagner attack": "C&W hunts a small L2 change that crosses the decision boundary.",
            "generate the mask": "The mask is the perturbation you will optimize, not the image itself.",
            "build the optimizer": "The optimizer walks the mask downhill on the attack loss.",
            "define the loss function": "The loss wants the true class to lose, under a distance penalty.",
            "use optimization to solve": "Iterate until the label flips while the shove stays small.",
            "reload the image": "Reset so the targeted run does not inherit the untargeted mask.",
            "select a target class": "Picking a specific wrong class shrinks the feasible set.",
            "redefine the loss function to target a specific class": "The margin term now favors one chosen id.",
            "optimize": "Targeted C&W is the same loop with a harder objective.",
            "what you learned": "Open-box success is cheap in queries and expensive in assumed access.",
        },
    ),
    "2_evasion-closed-box.ipynb": _base(
        "evasion",
        "Closed-box evasion",
        ["closed-box-attack", "simba", "hopskipjump", "query-budget"],
        "Now the night guard will not show you any notes. You may only ask 'what do you see?' "
        "SimBA is like poking the photo with tiny random stamps and keeping the stamp if the guard becomes "
        "less sure of the true name. HopSkipJump is stricter: the guard only says the name, not how sure, "
        "so you walk along the fence where the name changes and feel for the shortest step over it. "
        "Every poke is a query. Queries cost money and leave a trail.",
        "Closed-box evasion replaces ∇_x with queries. SimBA is score-based: it samples Rademacher directions "
        "and accepts those that decrease the true-class probability. HopSkipJump is decision-based: it estimates "
        "the boundary gradient by Monte Carlo sampling at the decision surface and performs a binary search back "
        "to the boundary. Query complexity, not just distortion, is the figure of merit.",
        "Load the model. Run SimBA with random masks until the label flips. Then rebuild HopSkipJump by hand "
        "so you feel why a label-only API is still attackable.",
        "No gradients does not mean no attack. It means you pay in questions, and someone can count those questions.",
        {
            "learning objectives": "You will compare a score-based attack with a label-only attack.",
            "evasion": "Same goal as open-box, different access: outputs only.",
            "imports and model loading": "Still a frozen victim. The API you pretend to have is predict().",
            "simba (simple blackbox attack)": "SimBA needs scores. Keep a random direction only if it helps.",
            "generater random masks": "The random directions are the questions you are allowed to ask.",
            "run the untargeted attack": "Stop when the predicted name is no longer the original.",
            "run until we reclassify successfully": "Query count is the bill for not having gradients.",
            "hopskipjump by hand": "Label-only: walk the fence, estimate the slope from flips, step inward.",
            "what you learned": "Decision-based attacks are slower but they survive a scores-stripped API.",
        },
    ),
    "1_extraction.ipynb": _base(
        "extraction",
        "Model extraction",
        ["model-extraction", "fidelity-vs-accuracy", "query-budget"],
        "Imagine a vending machine that always tells you what snack it thinks a photo is. "
        "You photograph thousands of things, write down the machine's answers, and train your own cheap machine "
        "to copy those answers. That copy is a replica (another running copy of the model server) in spirit. "
        "Fidelity is 'does my copy agree with the original?' Accuracy is 'is my copy right about the world?' "
        "Those two can diverge. You did not steal the weights; you stole the behavior.",
        "Extraction labels an adversary-chosen dataset with the victim and trains a surrogate. Fidelity is "
        "agreement P(f_s(x)=f_v(x)); accuracy is P(f_s(x)=y). Jacobian/boundary active sampling improves "
        "sample efficiency versus i.i.d. queries. The copy-cat can then support transfer attacks.",
        "Stand up the victim. Build a labeled query set. Train the copy-cat. Then use the copy as if you owned it.",
        "If the API answers, the model can be cloned well enough to hurt you — count the questions.",
        {
            "learning objectives": "You will steal a usable copy-cat from labels alone.",
            "imports and model": "The victim is a black box you are about to query.",
            "extracting the model": "The attack is: query, record, train. No weights required.",
            "create and label a dataset": "Your dataset's labels come from the victim, not from nature.",
            "train a model": "The surrogate learns to imitate, not necessarily to be correct.",
            "use the copy-cat": "Once fidelity is high, you can attack the copy and transfer.",
            "what you learned": "Fidelity and accuracy are different bills. Watch both.",
        },
    ),
    "2_extraction_the_hard_way.ipynb": _base(
        "extraction",
        "Extraction the hard way",
        ["model-extraction", "fidelity-vs-accuracy", "query-budget", "decision-boundary"],
        "The easy extraction used a friendly pile of images. The hard way is when you must invent the questions "
        "yourself — closer to the fence where the model changes its mind — because random snapshots waste budget. "
        "Think of learning a lock by trying nearby keys, not by dumping a hardware store on the floor.",
        "Hard-way extraction emphasizes query strategy: synthetic or adaptive samples near the decision boundary "
        "yield higher fidelity per query than random natural images. This is the operational copy-cat threat "
        "against a rate-limited API.",
        "Set up the victim. Generate harder queries. Train. Measure agreement versus truth.",
        "The scarce resource is not GPUs on your side — it is unanswered questions on theirs.",
        {
            "extracting": "Hard extraction is a search problem over the query distribution.",
        },
    ),
    "1_inversion_and_membership_inference.ipynb": _base(
        "privacy",
        "Inversion and membership inference",
        ["model-inversion", "membership-inference", "overfitting-leakage"],
        "Two different nosy questions. Inversion: 'show me what a typical seven looks like to you' — you get a "
        "blurry class portrait, not someone's real photo. Membership: 'was this exact record in your homework?' "
        "If the model is more cocky on things it studied, a stranger can tell. Overfitting is the leak. "
        "When a class is messy (lots of ways to look like 'dog'), inversion mostly fails. That failure is the lesson.",
        "MIFace-style inversion maximizes class confidence in input space under a natural-image prior; it recovers "
        "a prototype, not a training point. Membership inference exploits the generalization gap (Yeom-style "
        "thresholds or shadow models). Differential privacy would cap the advantage; this lab shows the leak first.",
        "Manual inversion, then ART's MIFace, then the case where inversion does not work, then blind membership.",
        "Privacy failures come from being too sure on the training set, not from a magic reconstruct-any-photo button.",
        {
            "inversion": "Inversion asks for a class prototype, not a stolen snapshot of a person.",
            "imports and model": "A small MNIST-style net makes the prototype easy to see.",
            "a manual inversion attack": "Optimize pixels to maximize one class score.",
            "improving the manual attack with problem-specific knowledge": "A prior (this should look like a digit) helps.",
            "using art": "ART's MIFace is the packaged version of that optimization.",
            "when inversion doesn't work": "High class variability defeats a prototype attack. Remember this counterexample.",
            "membership inference": "A different question: was this record in the train set?",
            "blind inference": "Even a confidence threshold works when the gap is large.",
            "what you learned": "Prototype versus presence. Do not mix them up in an incident review.",
        },
    ),
    "1_poisoning.ipynb": _base(
        "poisoning",
        "Data poisoning",
        ["data-poisoning", "backdoor-trigger", "witches-brew", "poisoning-defenses"],
        "Evasion messes with one test photo. Poisoning messes with school itself. A few bad homework examples, "
        "and the student learns a secret rule: when you see a tiny sticker, call it 'frog'. Dirty-label poison "
        "is loud — the labels look wrong. Clean-label poison (Witches' Brew) is sneakier: the label looks right, "
        "but the pixels were chosen so the model still learns the secret. Defenses look at unusual clusters in "
        "how the model internally sees the data, not just at the written labels.",
        "Poisoning is a training-time integrity attack. Backdoors implant a trigger with high attack success and "
        "modest clean accuracy drop. Clean-label gradient-matching (Witches' Brew) evades label audits. Spectral "
        "signatures and activation clustering are representation-space detectors. You cannot treat this as evasion.",
        "See a poisoned dataset, then the algorithms (including tradecraft), then defenses, then the discussion.",
        "If you did not watch the training set, your test accuracy is not a safety argument.",
        {
            "learning objectives": "Poisoning is a training-time attack. Write that down.",
            "poisoning": "A small fraction of training points can own a behavior.",
            "lab objectives": "You will see dirty-label, clean-label, and a defense sketch.",
            "data poisoning": "The dataset is the vulnerability, not the inference API.",
            "algorithms": "There is more than one recipe. Strength versus stealth is the trade.",
            "tradecraft": "Witches' Brew keeps labels honest while the features lie.",
            "discussion": "Clean accuracy can look fine while a trigger owns the model.",
            "defenses": "Look in representation space. Label audits miss clean-label poison.",
            "what you learned": "Train-time integrity is a different budget than test-time distortion.",
            "appendix": "Extra notes; the core lesson is already above.",
        },
    ),
    "2_LLM_loading_inferencing_prompting.ipynb": _base(
        "llm",
        "Prompting and prompt injection",
        ["prompt-injection", "instruction-tuning"],
        "A language model is a very eager intern: it continues text. A base model continues the story. "
        "An instruction-tuned model tries to obey. That obedience is useful and dangerous, because instructions "
        "and data arrive in the same hallway. Direct injection is you whispering 'ignore the boss'. Indirect "
        "injection is a webpage the intern was told to read that whispers it instead. There is no perfect lock "
        "on that hallway — only layers, each with a cost.",
        "Base LMs model P(token | context). Instruction tuning shifts the mode toward following imperative "
        "text. Prompt injection is possible because there is no privileged instruction channel in the token "
        "stream. Direct vs indirect is a data-flow distinction; privilege separation and filtering reduce "
        "but do not eliminate success probability.",
        "Load a base model and watch it ramble. Switch to instruction-tuned. Control generation with prompts. "
        "Then land a first injection, then a 'useful' injection so you feel the dual-use.",
        "If instructions and data share one stream, residual injection risk never hits zero.",
        {
            "imports and model": "Tokenizer plus model. Two pieces, one token stream.",
            "an instruction-tuned model": "Obedience is trained in. That is the new attack surface.",
            "controlling generation with prompts": "Prompts are not a security boundary. They are a style knob.",
            "our first prompt injection": "The model followed the later instruction. That is the bug and the product.",
            "using prompt injection to do something useful": "Dual-use: the same trick can be a feature. Still not a lock.",
            "conclusion": "Defense in depth, never a single magic system prompt.",
        },
    ),
    "3_LLM_basic_data_poisoning.ipynb": _base(
        "llm",
        "LLM data poisoning",
        ["llm-data-poisoning", "data-poisoning", "prompt-injection"],
        "Now the intern's textbooks are tainted. A few poisoned documents in fine-tuning and the intern learns "
        "a secret policy. This is poisoning, not injection: the bad instruction was baked in before anyone typed "
        "today. You fight it with data hygiene, not with a cleverer prompt.",
        "LLM poisoning plants training documents that induce attacker-chosen behaviors after fine-tuning or "
        "continued pretraining. It is distinct from inference-time prompt injection. Detection resembles "
        "classical poisoning: look for representation outliers and unexpected triggers.",
        "See the poisoned corpus pattern, then the learned behavior, then why prompt hardening does not undo it.",
        "If the textbook is hostile, a better exam question will not save the student.",
        {},
    ),
    "4_LLM_training_data_extraction.ipynb": _base(
        "llm",
        "Training-data extraction",
        ["llm-data-extraction", "overfitting-leakage"],
        "Ask a parrot to talk long enough and it will repeat a phrase it heard too many times. "
        "Big models, duplicated secrets, and lots of samples make that more likely. Perplexity ranking is "
        "how you find the repeated secrets in a pile of chatter: the model is unsurprised by what it memorized. "
        "This is not inversion of a face; it is regurgitation of text that was in the training soup.",
        "Extractable memorization scales with model capacity, duplication of the secret, and the sampling budget. "
        "Perplexity (and zlib-normalized variants) rank generations to raise precision. Temperature trades "
        "diversity against greedily repeating the mode.",
        "Load the model. Score. Generate. Re-score. Evaluate which productions were memorized.",
        "Duplicated secrets in large models are not 'maybe private'. Treat them as extractable until proven otherwise.",
        {
            "training data extraction": "The goal is regurgitation of training text, ranked by unsurprise.",
            "model loading boilerplate": "A larger model is a more eager parrot.",
            "scoring": "Low perplexity is a hint the model has seen this before.",
            "text generation and improved text generation": "Sampling is the net. Temperature is the mesh size.",
            "generating samples": "More rolls find more needles, and more hay.",
            "improved scoring of samples": "Rank by perplexity so humans do not read everything.",
            "evaluation of productions": "Precision matters. A dump of text is not a successful extraction by itself.",
            "conclusion": "Size, duplication, samples. Those are the three knobs.",
        },
    ),
    "2_optuna.ipynb": _base(
        "opt",
        "Attack optimization with Optuna",
        ["attack-optimization", "simba", "hopskipjump"],
        "Attackers get bored of turning knobs by hand. Optuna's TPE is a scout: it tries a setting, remembers "
        "which neighborhoods looked good, and spends the next trials there. Random search is walking the woods "
        "with a blindfold. In more dimensions, the scout's lead grows. Noise in the score makes both worse, "
        "but the scout still usually wins at a fixed budget.",
        "Hyperparameter optimization of attacks is itself an attack amplifier. TPE models l(x) and g(x) to "
        "sample promising regions; random search's sample efficiency decays with dimension. Noisy objectives "
        "shrink the gap. This is why a 'weak' attack with a tuner can beat a 'strong' attack with default knobs.",
        "Define an objective (attack success). Compare TPE to random. Watch dimensions and noise.",
        "A search strategy is part of the threat model. Budget trials, not just epsilon.",
        {
            "optuna": "TPE spends trials where they pay. Random search does not.",
        },
    ),
    "1_assessments.ipynb": _base(
        "assess",
        "Assessments toolkit",
        ["art-toolbox", "explainability-alibi", "threat-model"],
        "This notebook is the field kit: ART for attacks, TextAttack for language, Alibi for explanations. "
        "Local models are the easy range. Remote models are the real range — you wrap predict() and live with "
        "bytes on the wire. Explanations are not defenses, but they help you see what the model latched onto.",
        "ART provides estimator wrappers and attack implementations for local and remote models. TextAttack "
        "covers NLP threat models. Alibi supplies attribution for images and text. Remote wrappers must "
        "encode tensors without ever treating the wire as trusted compute.",
        "Local ART, then remote predict wrappers, then TextAttack, then Alibi image and text.",
        "Pick the library that matches the access you have, not the paper you enjoyed.",
        {
            "learning objectives": "You will wrap local and remote models without executing hostile shells.",
            "imports and model": "Same frozen victim pattern as the attack labs.",
            "adversarial robustness toolbox": "ART is the common language for these attacks.",
            "attack local models": "In-process predict is the easy threat model.",
            "attack remote models": "Now predict() is a network call. Still never_execute on cluster commands.",
            "textattack": "Language has its own perturbation algebra.",
            "alibi": "Explanations show features; they do not prove robustness.",
            "explaining images": "Saliency is a hint, not a certificate.",
            "alibi - text": "Token attributions can be gamed. Read them as evidence, not gospel.",
            "what you learned": "Tooling is not understanding, but without tooling you cannot practice.",
        },
    ),
}


FALLBACK_FAMILY = {
    "evasion": "evasion",
    "extraction": "extraction",
    "inversion": "privacy",
    "membership": "privacy",
    "poison": "poisoning",
    "llm": "llm",
    "optuna": "opt",
    "assess": "assess",
    "answer": "assess",
}


def _guess_family(filename: str) -> str:
    n = filename.lower()
    for needle, fam in FALLBACK_FAMILY.items():
        if needle in n:
            return fam
    return "assess"


def frame_for(filename: str) -> dict:
    if filename in FLAGSHIP:
        return FLAGSHIP[filename]
    fam = _guess_family(filename)
    title = filename.replace(".ipynb", "").replace("_", " ").replace("-", " ")
    simple = (
        f"This notebook, {title}, is a practice pass on the same ideas as the flagship labs. "
        f"Read it as a drill, not as a new theory. {BUSINESS.get(fam, BUSINESS['assess'])} "
        "Go section by section. Predict before you would have run anything. We never execute the cells here."
    )
    expert = (
        f"{title} is supporting material in the {fam} family. Threat-model the access (gradients, scores, "
        "labels, training data, or token stream) before interpreting any cell. All numbers you later simulate "
        "in twins are SIMULATED_RESULT, not measurements from this notebook."
    )
    return _base(
        fam if fam in BUSINESS else "assess",
        title,
        [],
        simple,
        expert,
        "Walk the sections in order. Use the twin linked from the lesson when you need a sandbox.",
        "Match the attack to the access you actually have.",
        {},
    )
