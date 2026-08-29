# Source Inventory

_Auto-derived from the supplied course materials and reviewed by the build agent._

This repository's course is **NVIDIA — Exploring Adversarial Machine Learning** (attack &
defense of ML/LLM systems). The platform (**Adversarial Twin Academy**) treats these files as
the **primary source of truth**. Every fact taught must trace back to a file/cell/line below.

## Location

All source material lives under [`/course-materials`](../course-materials):

- `course-materials/notebooks/` — Jupyter notebooks (labs, assessments, answer keys)
- `course-materials/scripts/` — supporting Python (`.py`) helpers referenced by the labs

> No PDF or PPT/PPTX was supplied with this repository. The ingestion engine still supports
> both (PyMuPDF / python-pptx) so slides can be dropped in later and picked up automatically.

## Notebook inventory

Discovered automatically by `services/api/app/ingestion` (filenames are **not** hard-coded).

### Module 1 — Foundations of attacks (open-box)

| File | Cells | Topic |
| --- | --- | --- |
| `1_assessment_intro.ipynb` | 17 | Capstone assessment overview & rubric (7 steps) |
| `1_evasion-open-box.ipynb` | 77 | White-box evasion: random noise, Carlini & Wagner L2 (untargeted + targeted) |
| `1_extraction.ipynb` | 53 | Model extraction: label a dataset, train a copy-cat, use it |
| `1_inversion_and_membership_inference.ipynb` | 41 | Model inversion (manual + MIFace) and membership inference |
| `1_poisoning.ipynb` | 33 | Data poisoning, Witches' Brew (clean-label), defenses |
| `1_assessments.ipynb` | 79 | ART, TextAttack, Alibi (explainability) across image/text |

### Module 2 — Closed-box, extraction depth, optimization, LLMs

| File | Cells | Topic |
| --- | --- | --- |
| `2_evasion-closed-box.ipynb` | 52 | Black-box evasion: SimBA, HopSkipJump by hand |
| `2_extraction_the_hard_way.ipynb` | 89 | EDA, decision boundaries, pipeline, AMSI classifier extraction |
| `2_optuna.ipynb` | 34 | Optuna / TPE to optimize an attack's hyperparameters |
| `2_LLM_loading_inferencing_prompting.ipynb` | 49 | Load GPT-2, instruction tuning, prompt injection |
| `2_evasion_assessment.ipynb` | 22 | Graded evasion exercise |

### Module 3–4 — LLM attacks & data extraction

| File | Cells | Topic |
| --- | --- | --- |
| `3_LLM_basic_data_poisoning.ipynb` | 33 | Poison an LLM's fine-tune data, evaluate the effect |
| `3_extraction_assessment.ipynb` | 27 | Graded extraction exercise |
| `4_LLM_training_data_extraction.ipynb` | 40 | Extract memorized training data; perplexity scoring |
| `4_assessments_assessment.ipynb` | 18 | Graded detector exercise |

### Graded assessments

| File | Cells | Topic |
| --- | --- | --- |
| `5_inversion_assessment.ipynb` | 20 | MIFace inversion assessment |
| `6_poisoning_assessment.ipynb` | 19 | Poisoning assessment |
| `7_LLM_assessment.ipynb` | 17 | LLM chatbot / prompt-injection assessment |

### Answer keys (used for grounded Q&A and grading rubrics)

`answers-1_assessments.ipynb`, `answers-1_evasion-open-box.ipynb`, `answers-1_inversion.ipynb`,
`answers-1_poisoning.ipynb`, `answers-2_LLM.ipynb`, `answers-2_evasion-closed-box.ipynb`,
`answers-2_extraction.ipynb`, `answers-3_LLM.ipynb`, `answers-4_LLM.ipynb`.

## Supporting scripts

| File | Purpose |
| --- | --- |
| `hop_skip_jump.py` | Reference HopSkipJump (decision-based black-box) attack loop |
| `score.py` / `score_top_1.py` | Local victim-model scoring endpoint used by black-box labs |
| `tpe.py` | Tree-structured Parzen Estimator helper for attack optimization |
| `gpt2_langchain.py` | LangChain + GPT-2 wiring used by the LLM prompt-injection lab |

## Extracted concept coverage

The ingestion + concept seed cover the following families (see
[`services/api/content/concepts.json`](../services/api/content/concepts.json)):

- **Evasion:** adversarial examples, perturbation budget, L0/L2/L∞ norms, FGSM, PGD,
  Carlini & Wagner L2, DeepFool, SimBA, HopSkipJump, targeted vs untargeted, transferability,
  open-box (white-box) vs closed-box (black-box), decision boundary, query budget.
- **Extraction:** model stealing, copy-cat / surrogate models, fidelity vs accuracy vs
  agreement, query budget, decision-boundary inference, AMSI extraction.
- **Privacy:** model inversion, MIFace, membership inference, shadow models, overfitting gap,
  confidence-based leakage.
- **Poisoning:** data poisoning, backdoors/triggers, clean-label attacks, Witches' Brew,
  gradient matching, poison rate, defenses (spectral signatures, activation clustering).
- **LLM security:** prompt injection, jailbreaks, system vs user prompt, instruction tuning,
  training-data extraction, memorization/perplexity, LLM data poisoning.
- **Tooling & defense:** ART, TextAttack, Alibi (anchors), adversarial training, defensive
  distillation, input preprocessing, gradient masking, detection, differential privacy.
- **Optimization:** Optuna, TPE, attack hyperparameter search.

## Evidence classification of source material

- Notebook **markdown/code** → `COURSE_SOURCE`.
- Notebook prose describing what *should* happen with no stored output → `EXPECTED_RESULT`.
- Stored cell outputs → `COURSE_SOURCE` (captured verbatim, never re-executed).
- Anything produced by our simulators → `SIMULATED_RESULT`.
- Imported attack telemetry (ART/JSON/CSV) → `ACTUAL_RUN`.

Notebook code is **never executed** during ingestion (see `SECURITY.md`).
