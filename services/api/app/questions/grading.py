"""Answer grading + misconception detection.

Works fully offline: MCQ/multi-select/sequence are graded exactly; short/free-response and
teach-back use a rubric of required key points (keyword + fuzzy token overlap). An LLM grader
can be layered on later behind the provider abstraction, but is never required.
"""
from __future__ import annotations

from ..models import Question
from ..retrieval.embeddings import tokenize


def _token_set(text: str) -> set[str]:
    return set(tokenize(text or ""))


def _keypoint_hit(answer_tokens: set[str], keypoint: str) -> bool:
    kp = _token_set(keypoint)
    if not kp:
        return False
    overlap = len(kp & answer_tokens) / len(kp)
    return overlap >= 0.6


def grade(question: Question, response: dict) -> dict:
    """Return {correct, score (0..1), matched, missing, detected_misconceptions, feedback}."""
    qtype = question.qtype
    ans = question.answer or {}

    if qtype in ("mcq", "prediction", "metric_diagnosis", "code_interpretation", "troubleshooting", "fill_fixme"):
        chosen = response.get("choice")
        correct_idx = ans.get("correct_index")
        correct = chosen == correct_idx
        detected = []
        if not correct and isinstance(chosen, int):
            detected = ans.get("distractor_misconceptions", {}).get(str(chosen), [])
            if isinstance(detected, str):
                detected = [detected]
        return {
            "correct": correct,
            "score": 1.0 if correct else 0.0,
            "matched": [],
            "missing": [],
            "detected_misconceptions": detected,
            "correct_answer": correct_idx,
        }

    if qtype in ("multi_select", "architecture"):
        chosen = set(response.get("choices", []))
        correct_set = set(ans.get("correct_indices", []))
        if not correct_set:
            return {"correct": False, "score": 0.0, "matched": [], "missing": [],
                    "detected_misconceptions": [], "correct_answer": []}
        tp = len(chosen & correct_set)
        fp = len(chosen - correct_set)
        score = max(0.0, (tp - fp) / len(correct_set))
        return {
            "correct": chosen == correct_set,
            "score": round(min(1.0, score), 3),
            "matched": sorted(chosen & correct_set),
            "missing": sorted(correct_set - chosen),
            "detected_misconceptions": [],
            "correct_answer": sorted(correct_set),
        }

    if qtype == "sequence":
        chosen = response.get("order", [])
        correct_order = ans.get("order", [])
        correct = chosen == correct_order
        # partial credit: fraction of adjacent pairs in the right relative order
        score = 1.0 if correct else _sequence_partial(chosen, correct_order)
        return {"correct": correct, "score": round(score, 3), "matched": [], "missing": [],
                "detected_misconceptions": [], "correct_answer": correct_order}

    # short_answer / free_response / explain_back -> rubric grading
    text = response.get("text", "")
    tokens = _token_set(text)
    keypoints = ans.get("key_points", [])
    matched = [kp for kp in keypoints if _keypoint_hit(tokens, kp)]
    missing = [kp for kp in keypoints if kp not in matched]
    score = len(matched) / len(keypoints) if keypoints else (1.0 if tokens else 0.0)

    detected = []
    for slug, triggers in (ans.get("misconception_triggers", {}) or {}).items():
        if any(_token_set(t) & tokens for t in triggers):
            detected.append(slug)

    return {
        "correct": score >= 0.7,
        "score": round(score, 3),
        "matched": matched,
        "missing": missing,
        "detected_misconceptions": detected,
        "correct_answer": ans.get("model_answer", ""),
    }


def _sequence_partial(chosen: list, correct: list) -> float:
    if not chosen or not correct:
        return 0.0
    pos = {v: i for i, v in enumerate(correct)}
    inb = [pos[v] for v in chosen if v in pos]
    if len(inb) < 2:
        return 0.0
    good = sum(1 for a, b in zip(inb, inb[1:]) if a < b)
    return good / (len(inb) - 1)


def build_why_wrong(question: Question, result: dict, misconceptions: dict) -> dict:
    """Assemble the signature 'Why am I wrong?' payload (spec §36)."""
    detected = result.get("detected_misconceptions", [])
    mc = None
    for slug in detected:
        if slug in misconceptions:
            mc = misconceptions[slug]
            break
    return {
        "your_answer": result.get("submitted"),
        "what_this_suggests": mc["belief"] if mc else "A gap between two closely related ideas.",
        "missing_distinction": mc["distinction"] if mc else question.explanation,
        "source_evidence": question.source_refs,
        "simple_correction": mc["correction"] if mc else question.explanation,
        "discriminating_question": mc.get("discriminating_question") if mc else None,
        "evidence_type": "COURSE_SOURCE" if question.source_refs else "TUTOR_INTERPRETATION",
    }
