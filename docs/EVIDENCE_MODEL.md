# Evidence model (non-negotiable)

Every important result the platform shows is tagged with exactly one evidence type, rendered as a
visible badge. This is the guarantee that keeps the platform honest: a simulation is never shown
as a measurement, and course claims are always traceable.

| Type | Meaning | Example | Badge |
| --- | --- | --- | --- |
| `COURSE_SOURCE` | Explicitly present in supplied NVIDIA material | A notebook cell, stored output, slide | 🔵 NVIDIA COURSE SOURCE |
| `EXPECTED_RESULT` | Course says what *should* happen; no stored proof | "this attack should succeed…" | 🟠 EXPECTED RESULT |
| `SIMULATED_RESULT` | Produced by one of our twins | Evasion twin ASR = 0.8 | 🟣 SIMULATION |
| `ACTUAL_RUN` | Imported from a real experiment / telemetry | An AIPerf/ART/JSON run you import | 🟢 ACTUAL RUN |
| `TUTOR_INTERPRETATION` | AI explanation derived from evidence | A tutor answer | 🟦 TUTOR INTERPRETATION |
| `EXTERNAL_RESEARCH` | Retrieved outside the supplied course | A Research-Mode citation | 🔴 EXTERNAL RESEARCH |

## Guarantees (enforced by tests — see `tests/test_evidence_integrity.py`)
- All `TwinStateEngine` outputs are `SIMULATED_RESULT`, never `ACTUAL_RUN`.
- Imported experiments are `ACTUAL_RUN`, and the **raw payload is never overwritten**.
- Every seeded concept the course discusses carries a `COURSE_SOURCE` reference.
- Every question in the bank has both an answer and source provenance.
- In Course Mode, unsupported questions get: *"This is not established by the supplied course
  material."* — rather than a fabricated answer.
- Tutor answers are labeled and carry citations.

## Where it shows up
- Tutor answers, twin results, notebook stored outputs, experiment cards, search results,
  assessment feedback, and the Q&A bank all render an `EvidenceBadge`.
- The **Content Integrity Dashboard** (`GET /api/admin/content-integrity`) reports sourced vs
  unsupported concepts and questions with/without provenance.
