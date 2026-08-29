"""Shim: simulation math lives in the installable `twin_engine` package (no I/O)."""

from __future__ import annotations

from twin_engine import TwinResult, available_twins, simulate, sweep

__all__ = ["TwinResult", "available_twins", "simulate", "sweep"]
