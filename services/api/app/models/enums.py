"""Enumerations shared across the domain models."""
from __future__ import annotations

import enum


class EvidenceType(str, enum.Enum):
    """The non-negotiable evidence model (spec §5).

    Rendered as visible badges everywhere. A simulation is NEVER shown as an actual run.
    """

    COURSE_SOURCE = "COURSE_SOURCE"          # explicitly present in supplied NVIDIA material
    EXPECTED_RESULT = "EXPECTED_RESULT"      # course says it should happen; no stored proof
    SIMULATED_RESULT = "SIMULATED_RESULT"    # produced by one of our twins
    ACTUAL_RUN = "ACTUAL_RUN"                # imported from a real experiment / telemetry
    TUTOR_INTERPRETATION = "TUTOR_INTERPRETATION"  # AI-generated explanation from evidence
    EXTERNAL_RESEARCH = "EXTERNAL_RESEARCH"  # retrieved outside the supplied course


class SourceType(str, enum.Enum):
    NOTEBOOK = "notebook"
    NOTEBOOK_CELL = "notebook_cell"
    PDF = "pdf"
    PPTX = "pptx"
    SCRIPT = "script"
    NOTE = "note"


class CellType(str, enum.Enum):
    MARKDOWN = "markdown"
    CODE = "code"
    RAW = "raw"


class LearningDepth(str, enum.Enum):
    SCHOOL = "school"
    ENGINEER = "engineer"
    RESEARCH = "research"


class QuestionType(str, enum.Enum):
    MCQ = "mcq"
    MULTI_SELECT = "multi_select"
    SHORT_ANSWER = "short_answer"
    FREE_RESPONSE = "free_response"
    EXPLAIN_BACK = "explain_back"
    PREDICTION = "prediction"
    SEQUENCE = "sequence"
    ARCHITECTURE = "architecture"
    METRIC_DIAGNOSIS = "metric_diagnosis"
    CODE_INTERPRETATION = "code_interpretation"
    FILL_FIXME = "fill_fixme"
    TROUBLESHOOTING = "troubleshooting"


class BloomLevel(int, enum.Enum):
    """Assessment progression (spec §69). Higher = deeper transfer."""

    RECALL = 1
    EXPLAIN = 2
    PREDICT = 3
    DIAGNOSE = 4
    OPTIMIZE = 5
    DESIGN = 6
    DEFEND = 7


class TutorMode(str, enum.Enum):
    COURSE = "course"      # only supplied sources + imported actual evidence
    RESEARCH = "research"  # may use external retrieval, clearly labeled


class MessageRole(str, enum.Enum):
    LEARNER = "learner"
    TUTOR = "tutor"
    SYSTEM = "system"


# Evidence weighting for the mastery model (spec §14). Viewing is NOT mastery.
EVIDENCE_WEIGHT = {
    "viewed": 0.05,
    "recognition": 0.10,
    "recall": 0.35,
    "explain": 0.55,
    "predict": 0.70,
    "diagnose": 0.80,
    "apply": 0.95,
    "design_defend": 1.0,
}
