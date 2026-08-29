# Commercialization

## The product is the engine, not one course
The long-term value is a **digital-twin technical learning platform**: source-grounded ingestion, a
concept graph, an active-learning engine, attack/defense (or system) simulators, evidence integrity,
and notebook understanding. Adversarial ML is the flagship course, not the ceiling.

## Multi-course by design
Courses are content-driven: a `Course` owns source artifacts; concepts/twins/lessons/questions are
data (`app/seed/*`, `content/questions/*`), not hard-coded UI. Adding a subject means adding
materials + a concept/twin/Q&A pack — no re-architecture. Future subjects: GPU infrastructure,
Kubernetes, data-center ops, cybersecurity, cloud architecture, agentic AI.

## Architected-for (not built now)
Per the brief, we **architect for** but deliberately do not spend effort implementing: organizations,
instructors/cohorts, instructor analytics, white-labeling, SSO, and billing. The data model isolates
learner state per `User`, and the API is course-scoped, so these are additive:
- Orgs/cohorts → group `User`s; scope dashboards to a cohort.
- Instructor analytics → aggregate existing `MasteryState`/`QuestionAttempt`/`ProviderTrace`.
- White-labeling → theme tokens already centralized in CSS variables.
- SSO/billing → gateway concerns in front of the API.

## Cost governance
Provider usage is traced (`ProviderTrace`) and surfaced in a cost dashboard; a monthly token budget
setting exists. Offline defaults prevent accidental spend while building content.
