"""Source ingestion pipeline.

Discovers supported files under course-materials, parses them WITHOUT executing any code,
persists artifacts / cells / retrievable spans with full provenance, classifies evidence, and
embeds spans for hybrid search. Re-ingestion is idempotent and skips unchanged files.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..ids import artifact_id, cell_id, span_id
from ..models import Course, NotebookCell, SourceArtifact, SourceSpan
from ..retrieval.embeddings import get_embedding_provider
from .documents import parse_pdf, parse_pptx
from .signals import extract_signals, module_from_filename

NOTEBOOK_EXTS = {".ipynb"}
SCRIPT_EXTS = {".py"}
PDF_EXTS = {".pdf"}
PPTX_EXTS = {".pptx", ".ppt"}
MAX_SPAN_CHARS = 1800


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "ignore")).hexdigest()[:16]


def _estimate_tokens(text: str) -> int:
    return max(1, len(text) // 4)


def _read_notebook(path: Path) -> dict:
    try:
        import nbformat

        return nbformat.read(str(path), as_version=4)
    except Exception:
        return json.loads(path.read_text(encoding="utf-8", errors="ignore"))


def _stringify_output(out: dict) -> str:
    ot = out.get("output_type")
    if ot == "stream":
        return "".join(out.get("text", []))
    if ot in ("execute_result", "display_data"):
        data = out.get("data", {})
        if "text/plain" in data:
            return "".join(data["text/plain"])
        return f"[{', '.join(data.keys())}]"
    if ot == "error":
        return f"{out.get('ename', 'Error')}: {out.get('evalue', '')}"
    return ""


def get_or_create_course(db: Session) -> Course:
    course = db.scalar(select(Course).where(Course.slug == "nvidia-adversarial-ml"))
    if course:
        return course
    course = Course(
        slug="nvidia-adversarial-ml",
        title="Exploring Adversarial Machine Learning",
        provider="NVIDIA",
        description=(
            "Attack and defense of ML/LLM systems: evasion, extraction, model inversion, "
            "membership inference, data poisoning, and LLM security."
        ),
    )
    db.add(course)
    db.flush()
    return course


def _chunk(text: str, limit: int = MAX_SPAN_CHARS) -> list[str]:
    text = text.strip()
    if len(text) <= limit:
        return [text] if text else []
    chunks, buf = [], []
    size = 0
    for para in text.split("\n\n"):
        if size + len(para) > limit and buf:
            chunks.append("\n\n".join(buf))
            buf, size = [], 0
        buf.append(para)
        size += len(para) + 2
    if buf:
        chunks.append("\n\n".join(buf))
    return chunks


def ingest_notebook(db: Session, course: Course, path: Path) -> SourceArtifact:
    nb = _read_notebook(path)
    module, order = module_from_filename(path.name)
    raw = path.read_text(encoding="utf-8", errors="ignore")
    artifact = _upsert_artifact(
        db, course, path, source_type="notebook", module=module, order=order, content_hash=_hash(raw)
    )
    provider = get_embedding_provider()
    section = ""
    for i, cell in enumerate(nb.get("cells", [])):
        cell_type = cell.get("cell_type", "raw")
        src = cell.get("source", "")
        if isinstance(src, list):
            src = "".join(src)
        signals = extract_signals(src, cell_type)
        if signals.get("headings"):
            section = signals["headings"][-1].lstrip("# ").strip()

        outputs, has_output = [], False
        for out in cell.get("outputs", []) or []:
            s = _stringify_output(out)
            if s:
                outputs.append({"type": out.get("output_type"), "text": s[:4000]})
                has_output = True

        db.add(
            NotebookCell(
                id=cell_id(artifact.id, i),
                artifact_id=artifact.id,
                cell_index=i,
                cell_type=cell_type,
                source=src,
                outputs=outputs,
                has_stored_output=has_output,
                execution_count=cell.get("execution_count"),
                section=section,
                signals=signals,
            )
        )

        # Build retrievable spans for markdown + code (kept small & focused).
        locator = f"cell:{i}"
        seq = 0
        if src.strip():
            kind = "markdown" if cell_type == "markdown" else "code"
            for chunk in _chunk(src):
                span = SourceSpan(
                    id=span_id(artifact.id, locator, kind, seq),
                    artifact_id=artifact.id,
                    course_id=course.id,
                    source_type="notebook",
                    filename=path.name,
                    cell_index=i,
                    kind=kind,
                    section=section,
                    text=chunk,
                    token_estimate=_estimate_tokens(chunk),
                    evidence_type="COURSE_SOURCE",
                    embedding=provider.embed(f"{section}\n{chunk}"),
                )
                db.add(span)
                seq += 1
        # Stored outputs become their own evidence spans (still COURSE_SOURCE, but tagged).
        out_seq = 0
        for o in outputs:
            span = SourceSpan(
                id=span_id(artifact.id, locator, "output", out_seq),
                artifact_id=artifact.id,
                course_id=course.id,
                source_type="notebook",
                filename=path.name,
                cell_index=i,
                kind="output",
                section=section,
                text=o["text"][:MAX_SPAN_CHARS],
                token_estimate=_estimate_tokens(o["text"]),
                evidence_type="COURSE_SOURCE",
                embedding=provider.embed(o["text"][:MAX_SPAN_CHARS]),
            )
            db.add(span)
            out_seq += 1
    db.flush()
    return artifact


def ingest_script(db: Session, course: Course, path: Path) -> SourceArtifact:
    text = path.read_text(encoding="utf-8", errors="ignore")
    module, order = module_from_filename(path.name)
    artifact = _upsert_artifact(
        db, course, path, source_type="script", module=module, order=order, content_hash=_hash(text)
    )
    provider = get_embedding_provider()
    locator = f"file:{path.name}"
    for seq, chunk in enumerate(_chunk(text)):
        db.add(
            SourceSpan(
                id=span_id(artifact.id, locator, "code", seq),
                artifact_id=artifact.id,
                course_id=course.id,
                source_type="script",
                filename=path.name,
                kind="code",
                section=path.name,
                text=chunk,
                token_estimate=_estimate_tokens(chunk),
                evidence_type="COURSE_SOURCE",
                embedding=provider.embed(chunk),
            )
        )
    db.flush()
    return artifact


def ingest_document(db: Session, course: Course, path: Path, source_type: str) -> SourceArtifact | None:
    units = parse_pdf(str(path)) if source_type == "pdf" else parse_pptx(str(path))
    if not units:
        return None
    module, order = module_from_filename(path.name)
    artifact = _upsert_artifact(
        db, course, path, source_type=source_type, module=module, order=order,
        content_hash=_hash(str(path.stat().st_mtime)),
    )
    provider = get_embedding_provider()
    seq = 0
    for u in units:
        locator = f"page:{u.index}"
        for kind_seq, chunk in enumerate(_chunk(u.text)):
            db.add(
                SourceSpan(
                    id=span_id(artifact.id, locator, "text", kind_seq),
                    artifact_id=artifact.id,
                    course_id=course.id,
                    source_type=source_type,
                    filename=path.name,
                    page=u.index,
                    kind="text",
                    section=u.title,
                    text=chunk,
                    token_estimate=_estimate_tokens(chunk),
                    evidence_type="COURSE_SOURCE",
                    embedding=provider.embed(f"{u.title}\n{chunk}"),
                )
            )
            seq += 1
    db.flush()
    return artifact


def _upsert_artifact(
    db: Session, course: Course, path: Path, *, source_type: str, module: str, order: int,
    content_hash: str,
) -> SourceArtifact:
    rel = str(path.relative_to(Path(settings.course_materials_dir)))
    aid = artifact_id(rel)
    existing = db.get(SourceArtifact, aid)
    if existing is None:
        existing = db.scalar(
            select(SourceArtifact).where(
                SourceArtifact.course_id == course.id, SourceArtifact.relative_path == rel
            )
        )
    if existing:
        # Idempotent re-ingest: drop children and rebuild if content changed.
        if existing.content_hash == content_hash:
            return existing
        for cell in list(existing.cells):
            db.delete(cell)
        for span in list(existing.spans):
            db.delete(span)
        existing.content_hash = content_hash
        existing.module = module
        existing.order_index = order
        existing.filename = path.name
        db.flush()
        return existing
    artifact = SourceArtifact(
        id=aid,
        course_id=course.id,
        source_type=source_type,
        filename=path.name,
        relative_path=rel,
        title=path.stem.replace("_", " ").replace("-", " ").title(),
        module=module,
        order_index=order,
        content_hash=content_hash,
    )
    db.add(artifact)
    db.flush()
    return artifact


def ingest_all(db: Session, materials_dir: str | None = None) -> dict:
    root = Path(materials_dir or settings.course_materials_dir)
    course = get_or_create_course(db)
    stats = {"notebooks": 0, "scripts": 0, "pdfs": 0, "pptx": 0, "skipped": 0}
    if not root.exists():
        return {"course": course.slug, "materials_dir": str(root), "error": "missing", **stats}

    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        ext = path.suffix.lower()
        try:
            if ext in NOTEBOOK_EXTS:
                ingest_notebook(db, course, path)
                stats["notebooks"] += 1
            elif ext in SCRIPT_EXTS:
                ingest_script(db, course, path)
                stats["scripts"] += 1
            elif ext in PDF_EXTS:
                if ingest_document(db, course, path, "pdf"):
                    stats["pdfs"] += 1
                else:
                    stats["skipped"] += 1
            elif ext in PPTX_EXTS:
                if ingest_document(db, course, path, "pptx"):
                    stats["pptx"] += 1
                else:
                    stats["skipped"] += 1
        except Exception as exc:  # keep ingesting the rest
            stats.setdefault("errors", []).append(f"{path.name}: {exc}")
    db.commit()
    return {"course": course.slug, "materials_dir": str(root), **stats}
