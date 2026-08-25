# Learning engine

The platform is built around active learning, not passive reading.

## Active lesson loop
Lessons (`app/seed/lessons_data.py`) follow:
`EXPLAIN → PREDICT → EXPERIMENT → OBSERVE → EXPLAIN-BACK → DIAGNOSE → PRACTICE → MASTERY UPDATE`.
Predictions are captured **before** the twin reveals its result (`POST /api/twins/predict`), so
learners commit to a hypothesis first (desirable difficulty).

## Diagnostic (first run)
`GET /api/diagnostic` returns one question per targeted concept spanning the whole course.
`POST /api/diagnostic/submit` grades them, seeds mastery, creates review cards for gaps, and returns
a **mastery heatmap** plus a **recommended next 30 minutes**.

## Misconception engine
13 explicitly-modeled confusions (`app/seed/misconceptions_data.py`) — e.g. open-box vs closed-box,
score-based vs decision-based, extraction vs inversion, clean-label stealth, distillation as false
robustness, simulated vs actual. Wrong MCQ options and free-response phrases map to misconception
slugs; detected misconceptions are tagged on the learner's mastery state and power the **"Why am I
wrong?"** experience (`app/questions/grading.py::build_why_wrong`).

## Question engine & grading
108 curated, source-grounded questions across 9 sections (see [QA_BANK](QA_BANK.md)) spanning 11
types and all 7 Bloom levels. Choice types are graded exactly (multi-select/architecture give
partial credit); free-form types use a key-point rubric offline. Every attempt updates mastery and,
on a miss, creates an FSRS review card.

## Assessment arena
`app/routers/assessment.py` presents design-and-defend scenarios and grades **reasoning** (60%)
over the chosen option (40%), matching the capstone assessment's intent (spec §33). A 7-level
progression (Recall → Defend) tracks transfer beyond recall.

## Teach-back
`POST /api/tutor/teach-back` analyzes a learner's own explanation against a concept's key ideas,
returns correctly-explained / missing / possibly-confused, and counts strongly toward mastery.
