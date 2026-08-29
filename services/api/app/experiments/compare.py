"""Experiment comparison workbench + confounder detection (spec §45) and explainer (spec §44)."""
from __future__ import annotations

from ..models import Experiment

# Metadata fields that, if they differ, make a comparison unfair.
CONFOUNDERS = {
    "model": "Models differ",
    "model_name": "Models differ",
    "gpu": "GPU hardware differs",
    "gpu_type": "GPU hardware differs",
    "gpu_count": "GPU counts differ",
    "dataset": "Datasets differ",
    "precision": "Numerical precision differs",
    "engine": "Serving/engine differs",
    "concurrency": "Concurrency differs",
    "cache_state": "Cache state differs (one cold, one warm)",
    "worker_count": "Worker counts differ",
    "attack": "Attack methods differ",
    "epsilon": "Perturbation budgets differ",
}

HIGHER_IS_BETTER = {"attack_success_rate", "fidelity", "accuracy", "clean_accuracy",
                    "robust_accuracy", "auc"}
LOWER_IS_BETTER = {"queries", "l2_distortion", "linf_distortion", "latency_ms"}


def detect_confounders(a: Experiment, b: Experiment) -> list[str]:
    warnings = []
    ma, mb = a.metadata_ or {}, b.metadata_ or {}
    for key, msg in CONFOUNDERS.items():
        if key in ma and key in mb and ma[key] != mb[key]:
            warnings.append(f"{msg}: {ma[key]} vs {mb[key]}.")
    return warnings


def _normalized(exp: Experiment) -> dict:
    """Compute per-GPU normalized metrics where the metadata allows it."""
    out = {}
    m = exp.metrics or {}
    meta = exp.metadata_ or {}
    gpus = meta.get("gpu_count")
    if gpus and isinstance(gpus, (int, float)) and gpus > 0:
        for k in ("throughput", "requests_per_sec", "tokens_per_sec"):
            if k in m:
                out[f"{k}_per_gpu"] = round(m[k] / gpus, 4)
    return out


def compare(a: Experiment, b: Experiment) -> dict:
    ma, mb = a.metrics or {}, b.metrics or {}
    shared = sorted(set(ma) & set(mb))
    deltas = []
    for key in shared:
        va, vb = ma[key], mb[key]
        if not isinstance(va, (int, float)) or not isinstance(vb, (int, float)):
            continue
        delta = vb - va
        pct = (delta / va * 100) if va else None
        better = None
        if key in HIGHER_IS_BETTER:
            better = "b" if delta > 0 else ("a" if delta < 0 else "tie")
        elif key in LOWER_IS_BETTER:
            better = "b" if delta < 0 else ("a" if delta > 0 else "tie")
        deltas.append({
            "metric": key, "a": va, "b": vb, "delta": round(delta, 4),
            "pct_change": round(pct, 2) if pct is not None else None, "better": better,
        })
    return {
        "a": {"id": a.id, "name": a.name},
        "b": {"id": b.id, "name": b.name},
        "deltas": deltas,
        "confounders": detect_confounders(a, b),
        "normalized": {"a": _normalized(a), "b": _normalized(b)},
        "evidence_type": "ACTUAL_RUN",
        "caveat": "Differences may be caused by the confounders listed above, not by the change you "
                  "intended to study. Correlation is not causation.",
    }


def explain_experiment(exp: Experiment) -> dict:
    """The structured experiment explainer (spec §44)."""
    m = exp.metrics or {}
    facts = [f"{k} = {v}" for k, v in m.items()]
    return {
        "what_happened": facts or ["No numeric metrics were parsed from this import."],
        "important_changes": "Compare against another run in the workbench to quantify changes.",
        "likely_explanations": _hypotheses(exp),
        "alternative_explanations": [
            "Measurement noise or too few samples.",
            "Warmup/caching differences.",
            "A confounded setting (see comparison warnings).",
        ],
        "what_to_check_next": [
            "Repeat the run to estimate variance.",
            "Hold model, dataset, and budget fixed across runs.",
            "Record GPU/engine/precision so comparisons are fair.",
        ],
        "course_connection": _course_links(exp),
        "evidence_type": "ACTUAL_RUN",
        "caveat": "These are hypotheses about an imported measurement, not proven causes.",
    }


def _hypotheses(exp: Experiment) -> list[str]:
    m = exp.metrics or {}
    out = []
    if m.get("queries", 0) and m.get("attack_success_rate", 0):
        out.append("Higher query budgets typically raise black-box attack success.")
    if "l2_distortion" in m:
        out.append("Lower L2 distortion suggests a stronger/optimized attack (e.g. C&W).")
    if "auc" in m and m["auc"] > 0.6:
        out.append("AUC well above 0.5 indicates real membership leakage (likely overfitting).")
    if not out:
        out.append("Interpret metrics relative to a matched baseline run.")
    return out


def _course_links(exp: Experiment) -> list[str]:
    m = exp.metrics or {}
    links = []
    if "attack_success_rate" in m or "l2_distortion" in m:
        links.append("Evasion module: Carlini & Wagner and closed-box attacks.")
    if "fidelity" in m:
        links.append("Extraction module: fidelity vs accuracy of a copy-cat.")
    if "auc" in m:
        links.append("Privacy module: membership inference and overfitting.")
    if "poison_rate" in m:
        links.append("Poisoning module: poison rate vs stealth.")
    return links or ["Adversarial ML foundations."]
