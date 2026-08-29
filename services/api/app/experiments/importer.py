"""Actual-result importer (spec §43). Stores imports as ACTUAL_RUN; never overwrites raw payload.

Supports JSON, CSV, and a light ART-style attack-result shape. Metrics are normalized into a
common vocabulary (attack_success_rate, queries, l2, linf, fidelity, accuracy, latency_ms...).
"""
from __future__ import annotations

import csv
import io
import json

# Canonical metric aliases -> normalized key.
METRIC_ALIASES = {
    "asr": "attack_success_rate", "attack_success_rate": "attack_success_rate",
    "success_rate": "attack_success_rate", "success": "attack_success_rate",
    "queries": "queries", "num_queries": "queries", "query_count": "queries",
    "l2": "l2_distortion", "l2_norm": "l2_distortion", "l2_distortion": "l2_distortion",
    "linf": "linf_distortion", "linf_norm": "linf_distortion", "l_inf": "linf_distortion",
    "fidelity": "fidelity", "agreement": "fidelity",
    "accuracy": "accuracy", "acc": "accuracy", "clean_accuracy": "clean_accuracy",
    "robust_accuracy": "robust_accuracy",
    "auc": "auc", "roc_auc": "auc",
    "latency_ms": "latency_ms", "latency": "latency_ms",
    "poison_rate": "poison_rate",
}

META_KEYS = {
    "model", "model_name", "precision", "dtype", "dataset", "gpu", "gpu_type", "gpu_count",
    "engine", "attack", "attack_name", "isl", "osl", "concurrency", "request_rate", "warmup",
    "cache_state", "worker_count", "budget", "query_budget", "timestamp", "seed", "epsilon",
}


def _coerce(v):
    if isinstance(v, (int, float)):
        return v
    try:
        return float(v)
    except (TypeError, ValueError):
        return v


def normalize_metrics(payload: dict) -> tuple[dict, dict]:
    metrics: dict = {}
    metadata: dict = {}
    for k, v in payload.items():
        key = k.strip().lower()
        if key in METRIC_ALIASES:
            metrics[METRIC_ALIASES[key]] = _coerce(v)
        elif key in META_KEYS:
            metadata[key] = _coerce(v)
        elif isinstance(v, (int, float)):
            metrics[key] = v  # keep unknown numeric metrics
        else:
            metadata[key] = v
    return metrics, metadata


def parse_json(text: str) -> list[dict]:
    data = json.loads(text)
    if isinstance(data, dict):
        # ART-style: {"results": [...]} or flat.
        if "results" in data and isinstance(data["results"], list):
            return data["results"]
        return [data]
    if isinstance(data, list):
        return data
    return []


def parse_csv(text: str) -> list[dict]:
    reader = csv.DictReader(io.StringIO(text))
    rows = []
    for row in reader:
        rows.append({k: _coerce(v) for k, v in row.items()})
    return rows


def parse_prometheus(text: str) -> list[dict]:
    """Very small Prometheus text-exposition parser → one metrics row."""
    row: dict = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        # name{labels} value timestamp
        if " " not in line:
            continue
        left, value, *rest = line.split()
        name = left.split("{", 1)[0]
        try:
            row[name] = float(value)
        except ValueError:
            row[name] = value
    return [row] if row else []


def parse_import(text: str, source_format: str) -> list[dict]:
    fmt = source_format.lower()
    if fmt in ("csv", "aiperf-csv"):
        return parse_csv(text)
    if fmt in ("prometheus", "prom"):
        return parse_prometheus(text)
    return parse_json(text)


def build_experiment_records(name: str, text: str, source_format: str) -> list[dict]:
    rows = parse_import(text, source_format)
    records = []
    for i, row in enumerate(rows):
        metrics, metadata = normalize_metrics(row)
        records.append({
            "name": f"{name}" if len(rows) == 1 else f"{name} #{i+1}",
            "source_format": source_format,
            "metrics": metrics,
            "metadata": metadata,
            "raw": row,
            "evidence_type": "ACTUAL_RUN",
        })
    return records
