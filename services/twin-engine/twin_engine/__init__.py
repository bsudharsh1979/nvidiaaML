"""Pure-Python digital-twin simulation math. No I/O. Never emits ACTUAL_RUN."""

from .catalog import TWIN_CATALOG, suggested_scenarios, twin_ids
from .core import TwinResult, available_twins, simulate, sweep
from .evidence import SIMULATED_RESULT, TwinEvidence

__all__ = [
    "SIMULATED_RESULT",
    "TWIN_CATALOG",
    "TwinEvidence",
    "TwinResult",
    "available_twins",
    "simulate",
    "suggested_scenarios",
    "sweep",
    "twin_ids",
]
