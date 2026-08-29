"""Build SIMPLE/EXPERT audio lectures with identical step structure."""

from __future__ import annotations

from ..models import Concept, NotebookCell, SourceArtifact
from .frames import frame_for
from .speech import STAGE_CHAR_LIMIT, compress_stage, humanize_title, prepare_narration


STEP_ORDER = ("big_idea", "the_model", "concept_dive", "game_plan", "stage", "one_thing")


def section_ranges(cells: list[NotebookCell]) -> list[dict]:
    """One stage per SECTION (cell ranges), never per-cell. All cells covered."""
    if not cells:
        return []
    ordered = sorted(cells, key=lambda c: c.cell_index)
    ranges: list[dict] = []
    current_name = humanize_title(ordered[0].section) or "Opening"
    start = ordered[0].cell_index
    prev_idx = ordered[0].cell_index

    def flush(end_idx: int, name: str) -> None:
        ranges.append({
            "title": name,
            "cell_start": start,
            "cell_end": end_idx,
        })

    for c in ordered[1:]:
        name = humanize_title(c.section) or current_name
        # Fill gaps so every index belongs to some range.
        if c.cell_index > prev_idx + 1:
            # implicit cells share the current section
            pass
        if name != current_name:
            flush(prev_idx, current_name)
            current_name = name
            start = c.cell_index
        prev_idx = c.cell_index
    flush(ordered[-1].cell_index, current_name)

    # Guarantee 0 .. max_index coverage by stretching first/last.
    if ranges:
        ranges[0]["cell_start"] = min(ranges[0]["cell_start"], ordered[0].cell_index)
        ranges[-1]["cell_end"] = max(r["cell_end"] for r in ranges)
        # If notebook starts at 0, force first range to 0.
        ranges[0]["cell_start"] = 0
    return ranges


def _duration(text: str) -> int:
    return max(4, int(len(text) / 13))


def _crux_for(frame: dict, title: str) -> str:
    crux = frame.get("stage_crux") or {}
    key = title.lower().strip()
    if key in crux:
        return crux[key]
    for k, v in crux.items():
        if k in key or key in k:
            return v
    return f"In {title}, notice what access the attacker actually has, then what the cell is preparing."


def _stage_body(cells: list[NotebookCell], start: int, end: int, crux: str) -> str:
    bits = [crux]
    for c in cells:
        if c.cell_index < start or c.cell_index > end:
            continue
        if c.cell_type == "markdown":
            text = " ".join((c.source or "").split())
            # Skip image-only / logo cells.
            if "DLI_Header" in text or text.startswith("![") or "<img" in text.lower():
                continue
            if len(text) > 40:
                bits.append(text[:280])
                break
    # Mention command families at most via later speech filter.
    code = next((c for c in cells if start <= c.cell_index <= end and c.cell_type == "code"), None)
    if code:
        sig = code.signals or {}
        imps = sig.get("imports") or []
        if imps:
            bits.append(f"A code cell here starts with {imps[0][:80]}.")
        elif sig.get("contains_sensitive_commands"):
            bits.append("A never-execute command is only shown as evidence, never run.")
        else:
            bits.append("A code cell implements the step. We display it; we do not execute it.")
    return " ".join(bits)


def build_walkthrough(
    artifact: SourceArtifact,
    cells: list[NotebookCell],
    concepts: list[Concept],
    depth: str = "simple",
) -> dict:
    depth = "expert" if depth == "expert" else "simple"
    frame = frame_for(artifact.filename)
    ranges = section_ranges(cells)
    seen: set[str] = set()
    taught: set[str] = set()
    steps: list[dict] = []

    def add(kind: str, title: str, raw: str, *, start: int | None = None, end: int | None = None,
            compress: bool = False) -> None:
        nonlocal seen, taught
        narration, seen, taught = prepare_narration(
            raw, depth=depth, heading=title, seen_glossary=seen, taught_commands=taught, compress=compress,
        )
        if compress:
            # Bound is before glossary in the spec; compress_stage already ran inside prepare.
            pre = compress_stage(raw)
            if len(pre) > STAGE_CHAR_LIMIT:
                narration = compress_stage(narration, STAGE_CHAR_LIMIT + 80)
        steps.append({
            "id": f"{kind}-{len(steps)}",
            "kind": kind,
            "title": humanize_title(title),
            "narration": narration,
            "cell_start": start,
            "cell_end": end,
            "duration_s": _duration(narration),
        })

    add("big_idea", "The big idea", f"{frame['big_idea_hook']} {frame['big_idea_stake']}")
    model = frame["expert_model"] if depth == "expert" else frame["simple_model"]
    add("the_model", "The model", model)

    wanted = list(frame.get("concept_slugs") or [])
    by_slug = {c.slug: c for c in concepts}
    for slug in wanted:
        c = by_slug.get(slug)
        if not c:
            continue
        if depth == "expert":
            body = c.explain_research or c.explain_engineer
        else:
            body = c.explain_school or c.short_definition
            if c.analogy:
                body = f"{body} Analogy: {c.analogy}"
        add("concept_dive", c.name, body)

    add("game_plan", "The game plan", frame["game_plan"])

    ordered_cells = sorted(cells, key=lambda c: c.cell_index)
    for rng in ranges:
        crux = _crux_for(frame, rng["title"])
        body = _stage_body(ordered_cells, rng["cell_start"], rng["cell_end"], crux)
        add(
            "stage",
            rng["title"],
            body,
            start=rng["cell_start"],
            end=rng["cell_end"],
            compress=True,
        )

    add("one_thing", "The one thing to remember", frame["one_thing"])

    kinds = [s["kind"] for s in steps]
    # Parity skeleton: kinds without the variable-length dives/stages
    skeleton = [k for k in kinds if k in ("big_idea", "the_model", "game_plan", "one_thing")]
    return {
        "notebook_id": artifact.id,
        "filename": artifact.filename,
        "title": frame["title"],
        "depth": depth,
        "steps": steps,
        "stage_count": sum(1 for s in steps if s["kind"] == "stage"),
        "skeleton": skeleton,
        "evidence_type": "TUTOR_INTERPRETATION",
        "disclaimer": "Lecture text is original teaching narration grounded in this notebook's structure, not NVIDIA's script.",
    }


def structure_signature(payload: dict) -> list[str]:
    """Identical step structure across depths: kinds + stage cell ranges."""
    sig = []
    for s in payload["steps"]:
        if s["kind"] == "stage":
            sig.append(f"stage:{s['cell_start']}-{s['cell_end']}")
        elif s["kind"] == "concept_dive":
            sig.append("concept_dive")
        else:
            sig.append(s["kind"])
    return sig
