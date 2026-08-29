"""Load curated, source-grounded questions from content/questions/*.json into the DB.

Validation + dedupe (spec §67): drops items missing an answer or provenance, and near-duplicate
prompts (by normalized token signature). Idempotent by external_id.
"""
from __future__ import annotations

import glob
import hashlib
import json
import os

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..models import Question
from ..retrieval.embeddings import tokenize


def _dedupe_hash(prompt: str) -> str:
    toks = sorted(set(tokenize(prompt)))
    return hashlib.sha256(" ".join(toks).encode()).hexdigest()[:16]


def _valid(item: dict) -> tuple[bool, str]:
    if not item.get("prompt"):
        return False, "missing prompt"
    if "answer" not in item:
        return False, "missing answer"
    if not item.get("source_refs"):
        return False, "missing source provenance"
    ans = item["answer"]
    qtype = item.get("qtype", "mcq")
    if qtype in ("mcq", "prediction", "metric_diagnosis", "code_interpretation",
                 "troubleshooting", "fill_fixme"):
        if "correct_index" not in ans:
            return False, "mcq without correct_index"
        if not item.get("options"):
            return False, "mcq without options"
    if qtype in ("short_answer", "free_response", "explain_back"):
        if not ans.get("key_points"):
            return False, "free-response without key_points"
    return True, ""


def load_questions(db: Session, questions_dir: str | None = None) -> dict:
    qdir = questions_dir or os.path.join(settings.content_dir, "questions")
    files = sorted(glob.glob(os.path.join(qdir, "*.json")))
    seen_hashes: set[str] = {
        q.dedupe_hash for q in db.scalars(select(Question)) if q.dedupe_hash
    }
    stats = {"files": len(files), "loaded": 0, "skipped_invalid": 0, "skipped_dupe": 0, "errors": []}
    for path in files:
        try:
            items = json.loads(open(path, encoding="utf-8").read())
        except Exception as exc:
            stats["errors"].append(f"{os.path.basename(path)}: {exc}")
            continue
        for item in items:
            ok, reason = _valid(item)
            if not ok:
                stats["skipped_invalid"] += 1
                continue
            h = _dedupe_hash(item["prompt"])
            ext_id = item.get("external_id") or h
            existing = db.scalar(select(Question).where(Question.external_id == ext_id))
            if not existing and h in seen_hashes:
                stats["skipped_dupe"] += 1
                continue
            q = existing or Question(external_id=ext_id)
            q.module = item.get("module", "General")
            q.qtype = item.get("qtype", "mcq")
            q.bloom = int(item.get("bloom", 1))
            q.difficulty = float(item.get("difficulty", 0.5))
            q.prompt = item["prompt"]
            q.options = item.get("options", [])
            q.answer = item["answer"]
            q.explanation = item.get("explanation", "")
            q.concept_slugs = item.get("concept_slugs", [])
            q.misconception_slugs = item.get("misconception_slugs", [])
            q.source_refs = item.get("source_refs", [])
            q.evidence_type = item.get("evidence_type", "COURSE_SOURCE")
            q.validated = True
            q.dedupe_hash = h
            if not existing:
                db.add(q)
            seen_hashes.add(h)
            stats["loaded"] += 1
    db.commit()
    return stats
