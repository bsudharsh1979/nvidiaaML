"""Lightweight intent detection for tutor actions (spec §11)."""
from __future__ import annotations

import re

INTENT_PATTERNS: list[tuple[str, str]] = [
    ("simpler", r"\b(simpler|simplify|eli5|explain like|school mode|easier)\b"),
    ("deeper", r"\b(deeper|research mode|more detail|advanced|mathematical|rigorous)\b"),
    ("analogy", r"\b(analogy|metaphor|like what|compare it to)\b"),
    ("show_source", r"\b(show source|view source|where.*(from|say)|citation|reference)\b"),
    ("show_notebook", r"\b(show.*notebook|which notebook|open notebook)\b"),
    ("explain_code", r"\b(explain.*code|line.by.line|what does this code)\b"),
    ("quiz", r"\b(quiz me|test me|challenge me|question me|assess me|interview me)\b"),
    ("hint", r"\b(hint|nudge|clue|don.?t reveal|do not reveal)\b"),
    ("compare", r"\b(compare|difference between|vs\.?|versus|contrast)\b"),
    ("show_twin", r"\b(show.*(twin|simulat)|run scenario|what happens if|digital twin)\b"),
    ("diagnose", r"\b(why did this happen|debug|diagnose|what went wrong)\b"),
    ("next", r"\b(what.*learn next|what should i|next step|recommend)\b"),
    ("teach_back", r"\b(let me (explain|teach)|teach.?back|i.?ll explain)\b"),
    ("telemetry", r"\b(how was this served|telemetry|these metrics|how this answer)\b"),
    ("explain", r"\b(explain|what is|what are|describe|how does|tell me about|define)\b"),
]

COMPILED = [(name, re.compile(pat, re.IGNORECASE)) for name, pat in INTENT_PATTERNS]


def detect_intent(text: str) -> str:
    for name, pat in COMPILED:
        if pat.search(text or ""):
            return name
    return "explain"
