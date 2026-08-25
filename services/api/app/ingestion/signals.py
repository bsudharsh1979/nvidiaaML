"""Lightweight signal extraction from source text (no execution, purely static)."""
from __future__ import annotations

import re

_SHELL_PREFIXES = ("!", "%%bash", "%sh")
_DANGEROUS = ("kubectl", "helm", "docker", "rm ", "rm -", "sudo", "curl", "wget", "pip install")


def module_from_filename(name: str) -> tuple[str, int]:
    """Infer a module label + ordering from a course filename.

    Examples: '1_evasion-open-box.ipynb' -> ('Module 1 — Foundations', 1)
    """
    base = name.lower()
    order = 999
    m = re.match(r"(\d+)", base)
    if m:
        order = int(m.group(1))
    if "answers-" in base:
        return ("Answer Keys", 90 + order)
    if "assessment" in base:
        return ("Assessments", 80 + order)
    if "evasion" in base:
        return ("Evasion", 10 + order)
    if "extraction" in base:
        return ("Extraction", 20 + order)
    if "inversion" in base or "membership" in base:
        return ("Inversion & Membership Inference", 30 + order)
    if "poison" in base:
        return ("Poisoning", 40 + order)
    if "optuna" in base or "tpe" in base:
        return ("Attack Optimization", 50 + order)
    if "llm" in base:
        return ("LLM Security", 60 + order)
    return ("General", order)


def extract_signals(source: str, cell_type: str) -> dict:
    signals: dict = {}
    lines = source.splitlines()

    headings = [ln.strip() for ln in lines if ln.strip().startswith("#") and cell_type == "markdown"]
    if headings:
        signals["headings"] = headings[:8]

    if cell_type == "code":
        shell = [ln.strip() for ln in lines if ln.strip().startswith(_SHELL_PREFIXES)]
        if shell:
            signals["shell_commands"] = shell[:20]
        dangerous = sorted({d.strip() for d in _DANGEROUS if d in source})
        if dangerous:
            # Flag static presence only; ingestion never executes anything.
            signals["contains_sensitive_commands"] = dangerous
        imports = [ln.strip() for ln in lines if ln.strip().startswith(("import ", "from "))]
        if imports:
            signals["imports"] = imports[:20]
        if re.search(r"\bFIXME\b|# your code here|# TODO", source, re.IGNORECASE):
            signals["has_exercise_placeholder"] = True

    # YAML / k8s manifests appearing in fenced blocks or raw text.
    if re.search(r"\bapiVersion:\s", source) and re.search(r"\bkind:\s", source):
        signals["kubernetes_manifest"] = True

    refs = re.findall(r"https?://[^\s\)\]]+", source)
    if refs:
        signals["references"] = refs[:12]

    return signals


def classify_section(headings_seen: list[str]) -> str:
    return headings_seen[-1] if headings_seen else ""
