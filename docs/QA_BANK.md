# Q&A Bank — source-grounded questions with answers (per section)

Every module ("section") of the NVIDIA Adversarial ML course ships a grounded question bank
under [`services/api/content/questions/`](../services/api/content/questions). Each item has an
**answer**, an **explanation**, **source provenance**, associated **concepts**, a **difficulty**,
a **Bloom level**, and an **evidence type**. Practice, Review, Diagnostic and Assessment all draw
from this bank. The loader (`app/questions/loader.py`) validates and de-duplicates on import and
drops any item missing an answer or provenance.

## Sections covered
`foundations`, `evasion`, `extraction`, `privacy` (inversion + membership inference),
`poisoning`, `llm` (LLM security), `optimization`, `defense`, `assessment`.

## Item schema

```jsonc
{
  "external_id": "evasion-recall-001",   // stable id (optional; hash used if omitted)
  "module": "Evasion",                    // section label (matches concept families/modules)
  "qtype": "mcq",                          // see types below
  "bloom": 1,                              // 1 Recall .. 7 Defend
  "difficulty": 0.3,                       // 0..1
  "prompt": "…",
  "options": ["…","…","…","…"],          // required for choice types
  "answer": {
    "correct_index": 2,                    // mcq / prediction / metric_diagnosis / code_interpretation / troubleshooting / fill_fixme
    "distractor_misconceptions": {"0": ["openbox-vs-closedbox"]},  // optional: wrong option -> misconception slug(s)

    "correct_indices": [0, 2],             // multi_select / architecture

    "order": ["a", "b", "c"],              // sequence

    "key_points": ["…", "…"],             // short_answer / free_response / explain_back (rubric)
    "model_answer": "…",                    // reference answer
    "misconception_triggers": {"slug": ["phrase"]}  // optional: phrase -> misconception slug
  },
  "explanation": "Why the answer is correct, in one or two sentences.",
  "concept_slugs": ["closed-box-attack"],
  "misconception_slugs": ["openbox-vs-closedbox"],
  "source_refs": [{"source_type": "notebook", "file": "2_evasion-closed-box.ipynb", "cell_index": 24}],
  "evidence_type": "COURSE_SOURCE"
}
```

## Question types (`qtype`)
`mcq`, `multi_select`, `short_answer`, `free_response`, `explain_back`, `prediction`,
`sequence`, `architecture`, `metric_diagnosis`, `code_interpretation`, `fill_fixme`,
`troubleshooting`.

## Grading
- Choice types are graded exactly (multi-select/architecture give partial credit).
- Free-form types are graded against `key_points` (token-overlap rubric) fully offline; an LLM
  grader can be layered on later behind the provider abstraction but is never required.
- Wrong answers can trigger the **"Why am I wrong?"** experience via `misconception_slugs` /
  `distractor_misconceptions` and automatically create an FSRS review card.
