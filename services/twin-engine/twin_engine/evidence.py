"""Evidence types the twin engine is allowed to emit.

ACTUAL_RUN is intentionally absent. Imported experiments (AIPerf / CSV /
Prometheus) live in the API layer and are the only source of that label.
"""

from __future__ import annotations

from typing import Literal, get_args

TwinEvidence = Literal["SIMULATED_RESULT"]
SIMULATED_RESULT: TwinEvidence = "SIMULATED_RESULT"

# Types the rest of the product uses — documented here so tests can assert
# the engine does not claim them.
EXTERNAL_EVIDENCE_TYPES = (
    "COURSE_SOURCE",
    "EXPECTED_RESULT",
    "ACTUAL_RUN",
    "TUTOR_INTERPRETATION",
    "EXTERNAL_RESEARCH",
)

ALLOWED_ENGINE_EVIDENCE = get_args(TwinEvidence)
assert ALLOWED_ENGINE_EVIDENCE == ("SIMULATED_RESULT",)
assert "ACTUAL_RUN" not in ALLOWED_ENGINE_EVIDENCE
