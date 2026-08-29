# Mastery model & spaced repetition

## Explainable mastery (`app/mastery/engine.py`)
Mastery is **evidence-weighted, not view-based**. Each interaction logs an evidence event
`(kind, quality, weight, bloom, hints_used)`. Kinds are weighted by sophistication:

```
viewed 0.05 · recognition 0.10 · recall 0.35 · explain 0.55 · predict 0.70 ·
diagnose 0.80 · apply 0.95 · design_defend 1.0
```

Mastery is a **recency- and sophistication-weighted average** of the credited quality of events
(newer, higher-Bloom evidence dominates); hints reduce credited quality. **Confidence** measures how
much corroborating, high-quality, *diverse* evidence exists. Viewing content barely moves the
needle — you must predict, explain, diagnose, apply, and defend to reach full mastery.

`GET /api/concepts/{slug}` and the progress dashboard expose the estimate; `explain()` returns a
human-readable rationale ("evidence so far is recall-level; predict/diagnose will raise it").

## Spaced repetition (`app/review/fsrs.py`)
A compact **FSRS**-style scheduler: stability and difficulty evolve per graded review (again/hard/
good/easy) and the next due date is the interval at which predicted recall decays to the target
retention (0.9). Cards are generated automatically from wrong answers, diagnostic gaps, and weak
concepts. The home screen surfaces **Reviews Due Today**.

> Implementation note: datetimes reloaded from SQLite are naive; the scheduler coerces them to
> UTC-aware before arithmetic (a bug caught by the test suite).

## Bloom progression (assessment levels)
`Recall → Explain → Predict → Diagnose → Optimize → Design → Defend`. `GET /api/assessment/levels`
reports the highest level for which the learner has produced passing evidence.
