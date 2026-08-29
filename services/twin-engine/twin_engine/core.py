"""Canonical TwinStateEngine: dispatch, clamp, sweep, time-series.

All numbers are pedagogical simulations of *direction and trade-offs*, not
measurements of a particular real model.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable

from .evidence import SIMULATED_RESULT, TwinEvidence


def clamp(x: float, lo: float = 0.0, hi: float = 1.0) -> float:
    if x != x:  # NaN
        return lo
    if x == float("inf"):
        return hi
    if x == float("-inf"):
        return lo
    return max(lo, min(hi, x))


def round_outputs(d: dict) -> dict:
    out = {}
    for k, v in d.items():
        if isinstance(v, float):
            out[k] = round(v, 4)
        else:
            out[k] = v
    return out


def time_series(final: dict, steps: int = 8) -> list[dict]:
    """Synthetic progress series so the UI can chart a run over 'time'."""
    series: list[dict] = []
    for t in range(steps):
        frac = (t + 1) / steps
        metrics = {}
        for k, v in final.items():
            if isinstance(v, bool):
                metrics[k] = v if frac >= 1.0 else False
            elif isinstance(v, int) and not isinstance(v, bool):
                metrics[k] = int(round(v * frac))
            elif isinstance(v, float):
                metrics[k] = round(v * frac, 4)
            else:
                metrics[k] = v
        series.append({"t": t, "metrics": metrics})
    return series


@dataclass
class TwinResult:
    twin_slug: str
    inputs: dict
    outputs: dict
    evidence_type: TwinEvidence = SIMULATED_RESULT
    notes: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    teaching_points: list[str] = field(default_factory=list)
    series: list[dict] = field(default_factory=list)
    # Incident twin may stash ground truth here; the API MUST NOT serialize it
    # until the learner commits a diagnosis. Never put this on `outputs`.
    withheld: dict | None = None

    def __post_init__(self) -> None:
        if self.evidence_type != SIMULATED_RESULT:
            raise ValueError("twin-engine can only emit SIMULATED_RESULT")
        forbidden = "ACTUAL" + "_RUN"
        if forbidden in self.outputs:
            raise ValueError("outputs must not contain imported-run evidence")


SimFn = Callable[[dict], tuple[dict, list[str], list[str], list[str], dict | None]]


def _pack(fn_outputs: tuple) -> tuple[dict, list[str], list[str], list[str], dict | None]:
    """Normalize twin function returns to (outputs, notes, warnings, teaching, withheld)."""
    if len(fn_outputs) == 2:
        outputs, notes = fn_outputs
        return outputs, notes, [], [], None
    if len(fn_outputs) == 3:
        outputs, notes, extra = fn_outputs
        if extra is None or isinstance(extra, dict):
            return outputs, notes, [], [], extra
        return outputs, notes, list(extra), [], None
    if len(fn_outputs) == 5:
        return fn_outputs  # type: ignore[return-value]
    outputs, notes, warnings, teaching = fn_outputs
    return outputs, notes, warnings, teaching, None


# Imported lazily to keep core free of circular imports.
def _dispatch() -> dict[str, Callable]:
    from . import twins as T

    return {
        "evasion-budget": T.evasion,
        "extraction-budget": T.extraction,
        "membership-inference": T.membership,
        "inversion-lab": T.inversion,
        "poisoning-lab": T.poisoning,
        "prompt-injection": T.prompt_injection,
        "llm-extraction": T.llm_extraction,
        "attack-optimization": T.attack_opt,
        "defense-lab": T.defense,
        "incident-diagnosis": T.incident,
        "risk-radar": T.risk_radar,
    }


def available_twins() -> list[str]:
    return list(_dispatch().keys())


def simulate(twin_slug: str, inputs: dict | None = None) -> TwinResult:
    fn = _dispatch().get(twin_slug)
    if fn is None:
        raise KeyError(f"Unknown twin: {twin_slug}")
    inp = dict(inputs or {})
    outputs, notes, warnings, teaching, withheld = _pack(fn(inp))
    outputs = round_outputs(outputs)
    return TwinResult(
        twin_slug=twin_slug,
        inputs=inp,
        outputs=outputs,
        evidence_type=SIMULATED_RESULT,
        notes=notes,
        warnings=warnings,
        teaching_points=teaching,
        series=time_series(outputs),
        withheld=withheld,
    )


def sweep(twin_slug: str, control_key: str, values: list[float], base_inputs: dict | None = None) -> dict:
    series: dict[str, list] = {}
    for v in values:
        inp = dict(base_inputs or {})
        inp[control_key] = v
        res = simulate(twin_slug, inp)
        for mk, mv in res.outputs.items():
            if isinstance(mv, (int, float)) and not isinstance(mv, bool):
                series.setdefault(mk, []).append(mv)
    return {
        "x": values,
        "control": control_key,
        "series": series,
        "evidence_type": SIMULATED_RESULT,
    }


def finite(v: object) -> bool:
    if isinstance(v, bool):
        return True
    if isinstance(v, (int, float)):
        return math.isfinite(float(v)) and float(v) >= 0
    return True
