"""Optional PDF / PPTX parsing. Guarded imports keep the core install dependency-free.

If PyMuPDF / python-pptx are not installed, these return [] and ingestion simply skips them.
Drop a slide deck or PDF into course-materials and `pip install -r requirements-optional.txt`
to have them picked up automatically.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ParsedUnit:
    """A page (PDF) or slide (PPTX)."""

    index: int
    title: str
    text: str
    kind: str = "text"
    meta: dict = field(default_factory=dict)


def parse_pdf(path: str) -> list[ParsedUnit]:
    try:
        import fitz  # PyMuPDF
    except Exception:
        return []
    units: list[ParsedUnit] = []
    doc = fitz.open(path)
    for i, page in enumerate(doc):
        text = page.get_text("text") or ""
        title = ""
        for line in text.splitlines():
            if line.strip():
                title = line.strip()[:120]
                break
        units.append(ParsedUnit(index=i + 1, title=title, text=text, kind="pdf_page"))
    doc.close()
    return units


def parse_pptx(path: str) -> list[ParsedUnit]:
    try:
        from pptx import Presentation
    except Exception:
        return []
    units: list[ParsedUnit] = []
    prs = Presentation(path)
    for i, slide in enumerate(prs.slides):
        texts: list[str] = []
        title = ""
        for shape in slide.shapes:
            if not getattr(shape, "has_text_frame", False):
                continue
            for para in shape.text_frame.paragraphs:
                run_text = "".join(r.text for r in para.runs).strip()
                if run_text:
                    texts.append(run_text)
        if texts:
            title = texts[0][:120]
        notes = ""
        if slide.has_notes_slide and slide.notes_slide.notes_text_frame:
            notes = slide.notes_slide.notes_text_frame.text
        body = "\n".join(texts)
        if notes:
            body += f"\n\n[Speaker notes]\n{notes}"
        units.append(ParsedUnit(index=i + 1, title=title, text=body, kind="slide"))
    return units
