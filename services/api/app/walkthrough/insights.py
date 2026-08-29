"""Per-code-cell insight tabs (plain / why / business / should / verify / failure).

Generated from cell signals + section + notebook frame — never by executing code.
Stored outputs are labeled COURSE_SOURCE; expected behavior is EXPECTED_RESULT.
"""

from __future__ import annotations

from .speech import humanize_title


def _preview(src: str, n: int = 180) -> str:
    line = " ".join((src or "").split())
    return line[:n] + ("…" if len(line) > n else "")


def cell_insights(filename: str, cell: dict, frame: dict | None = None) -> dict:
    section = humanize_title(cell.get("section") or "")
    src = cell.get("source") or ""
    ctype = cell.get("cell_type") or "code"
    signals = cell.get("signals") or {}
    has_out = bool(cell.get("has_stored_output"))
    sensitive = signals.get("contains_sensitive_commands") or []
    is_exercise = bool(signals.get("has_exercise_placeholder"))
    imports = signals.get("imports") or []

    business = (
        frame.get("business_impact")
        if frame
        else "A production incident here is a security or privacy event, not a model-quality ticket."
    )

    if ctype != "code":
        return {
            "plain": f"This markdown cell frames {section or 'the next idea'} in {filename}.",
            "why": "Narrative cells teach the threat model before you touch code.",
            "business": business,
            "should": "You should finish this cell with a clear picture of what the next code is for.",
            "verify": "Check that you can restate the heading in one sentence.",
            "failure": "Skimming the markdown and jumping to code is how people mis-set the threat model.",
        }

    loads = bool(imports) and len(src) < 400
    plain = (
        f"This code cell in {section or filename} "
        + ("loads libraries. " if loads else "runs a lab step. ")
        + ("It contains an exercise placeholder you are meant to fill. " if is_exercise else "")
        + _preview(src)
    )
    why = (
        "It exists so you can see the exact API surface the attack or defense uses — "
        "not so this platform can execute it."
    )
    should = (
        "Expected: the cell either prepares tensors/models or reports a metric the lab is teaching. "
        "This is EXPECTED_RESULT, not a live run."
    )
    verify = (
        "If the notebook stored an output, compare it to what the markdown said should happen. "
        "Stored output is COURSE_SOURCE. Live execution is out of scope here."
        if has_out
        else "There is no stored output. Treat success as 'the code is readable and matches the section goal'."
    )
    failure = (
        "Common failure: treating a lab helper as production-ready attack code, or running shell "
        "commands this studio deliberately never executes."
    )
    if sensitive:
        failure = (
            f"This cell mentions {', '.join(sensitive)} — flagged never_execute. "
            "Do not paste it into a cluster. Read it as evidence of how the lab was run."
        )
    return {
        "plain": plain,
        "why": why,
        "business": business,
        "should": should,
        "verify": verify,
        "failure": failure,
    }
