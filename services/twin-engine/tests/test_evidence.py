"""Evidence integrity: the engine cannot emit ACTUAL_RUN."""

from __future__ import annotations

import ast
import pathlib

import pytest

from twin_engine import SIMULATED_RESULT, TwinResult, available_twins, simulate
from twin_engine.evidence import ALLOWED_ENGINE_EVIDENCE, EXTERNAL_EVIDENCE_TYPES


PKG = pathlib.Path(__file__).resolve().parents[1] / "twin_engine"


def test_allowed_evidence_is_only_simulated():
    assert ALLOWED_ENGINE_EVIDENCE == ("SIMULATED_RESULT",)
    assert "ACTUAL_RUN" not in ALLOWED_ENGINE_EVIDENCE
    assert "ACTUAL_RUN" in EXTERNAL_EVIDENCE_TYPES


@pytest.mark.parametrize("slug", available_twins())
def test_simulate_evidence_type(slug):
    res = simulate(slug, {})
    assert res.evidence_type == SIMULATED_RESULT
    assert res.evidence_type == "SIMULATED_RESULT"
    assert isinstance(res, TwinResult)


def test_constructor_rejects_actual_run():
    with pytest.raises(ValueError):
        TwinResult(twin_slug="x", inputs={}, outputs={}, evidence_type="ACTUAL_RUN")  # type: ignore[arg-type]


def test_constructor_rejects_actual_run_in_outputs():
    with pytest.raises(ValueError):
        TwinResult(twin_slug="x", inputs={}, outputs={"ACTUAL_RUN": 1})


def test_source_never_assigns_actual_run():
    """AST scan: twin math modules must not emit ACTUAL_RUN (docs in evidence.py are ok)."""
    hits = []
    for path in PKG.rglob("*.py"):
        if path.name == "evidence.py":
            continue
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and node.value == "ACTUAL_RUN":
                hits.append(str(path))
    assert hits == [], f"twin-engine source mentions ACTUAL_RUN: {hits}"
