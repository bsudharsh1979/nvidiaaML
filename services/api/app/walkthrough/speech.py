"""Speech naturalness + simple-mode glossary for audio lectures.

Voice quality bar:
- humanize titles (strip 2.3.4.1 numbering)
- headings never read twice
- each command family taught at most once per walkthrough
- tables summarized, never read aloud
- symbols spoken naturally
- no `?.` double punctuation
- stage narration ≤ ~620 chars before glossing
- simple-mode glossary: lowercase prose matches only, never inside proper nouns
  or existing parentheses, each term once
"""

from __future__ import annotations

import re

STAGE_CHAR_LIMIT = 620

# Terms glossed on first mention in SIMPLE mode. Keys must be lowercase.
GLOSSARY: dict[str, str] = {
    "replica": "another running copy of the model server",
    "epsilon": "the allowed amount of change to the input",
    "perturbation": "a tiny deliberate change to the input",
    "gradient": "the slope that tells you which nudge changes the model's answer fastest",
    "logits": "the raw scores the model assigns to each class before they become probabilities",
    "surrogate": "a stand-in model trained to imitate the original",
    "fidelity": "how often the stolen copy matches the original's answers",
    "query": "one ask of the model for a prediction",
    "poison": "training examples an attacker slipped in on purpose",
    "trigger": "a hidden pattern that flips the model to the attacker's class",
    "perplexity": "how surprised the model is by a piece of text",
    "tokenizer": "the piece that chops text into the model's input pieces",
    "backdoor": "a hidden behavior that only appears when a trigger is present",
    "overfitting": "memorizing the training set instead of learning the general pattern",
    "membership": "whether a record was in the training set",
    "distillation": "training a student model to copy a teacher's soft probabilities",
    "robustness": "still being right when someone tries to trick the input",
}

# Words that must not appear in simple-mode narration (unless already glossed as everyday speech).
SIMPLE_JARGON = (
    "asymptote",
    "monte-carlo",
    "monte carlo",
    "kerckhoffs",
    "lipschitz",
    "lagrangian",
    "hessian",
    "elbo",
    "minimax",
    "pac learning",
    "kl divergence",
    "kullback",
    "saddle point",
    "measure-theoretic",
)

COMMAND_FAMILIES = (
    ("art.attacks", "IBM's Adversarial Robustness Toolbox attack APIs"),
    ("art.estimators", "ART's model wrappers"),
    ("torch.optim", "PyTorch optimizers that walk downhill on a loss"),
    ("torch.nn", "PyTorch neural-network layers"),
    ("optuna", "Optuna, a library that searches hyperparameters for you"),
    ("transformers", "Hugging Face transformers, for loading language models"),
    ("textattack", "TextAttack, a library for attacking text models"),
    ("alibi", "Alibi, a library for explaining model predictions"),
    ("langchain", "LangChain, a library for wiring prompts and tools"),
)

_NUM_PREFIX = re.compile(r"^(?:(?:\d+\.)+\d+|\d+(?:\.\d+)+)\s+")
_MD_HEADING = re.compile(r"^#{1,6}\s*")
_ARROW = re.compile(r"\s*(?:→|->)\s*")
_FRAC = re.compile(r"\b(\d+)\s*/\s*(\d+)\b")
_EQUALS = re.compile(r"(?<![<>=!])=(?![=])")
_DOUBLE_PUNCT = re.compile(r"\?\.")
_TABLE_ROW = re.compile(r"^\s*\|.+\|\s*$", re.M)
_CODE_FENCE = re.compile(r"```.*?```", re.S)


def humanize_title(title: str) -> str:
    t = (title or "").strip()
    t = _MD_HEADING.sub("", t)
    t = _NUM_PREFIX.sub("", t)
    t = t.replace("`", "").strip(" -:").strip()
    return t or "this section"


def summarize_tables(text: str) -> str:
    if not _TABLE_ROW.search(text):
        return text
    rows = _TABLE_ROW.findall(text)
    n = len(rows)
    text = _TABLE_ROW.sub("", text)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return f"{text}\n\n(A table with {n} rows is summarized, not read aloud.)".strip()


def speak_symbols(text: str) -> str:
    text = _ARROW.sub(" then ", text)
    text = _FRAC.sub(r"\1 of \2", text)
    text = _EQUALS.sub(" equals ", text)
    # Slashes as "or" when they look like alternatives, not paths or URLs.
    def slash_or(m: re.Match) -> str:
        left, right = m.group(1), m.group(2)
        if "/" in left or "/" in right:
            return m.group(0)
        if re.search(r"https?:|www\.|\.[a-z]{2,4}$", left + right, re.I):
            return m.group(0)
        return f"{left} or {right}"

    text = re.sub(r"\b([A-Za-z][A-Za-z0-9+\-]{0,24})/([A-Za-z][A-Za-z0-9+\-]{0,24})\b", slash_or, text)
    text = _DOUBLE_PUNCT.sub("?", text)
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r"\s+,", ",", text)
    return text.strip()


def _inside_parens(text: str, idx: int) -> bool:
    depth = 0
    for i, ch in enumerate(text):
        if i >= idx:
            break
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
    return depth > 0


def apply_glossary(text: str, already: set[str] | None = None) -> tuple[str, set[str]]:
    """Gloss first mention of each term. Lowercase prose only; skip proper nouns and parens."""
    seen = set(already or [])
    for term, gloss in GLOSSARY.items():
        if term in seen:
            continue
        pattern = re.compile(rf"(?<![A-Za-z])({re.escape(term)})(?![A-Za-z])")
        match = None
        for m in pattern.finditer(text):
            # Skip if the source match isn't lowercase (proper-noun / title case).
            if m.group(1) != term:
                continue
            if _inside_parens(text, m.start()):
                continue
            # Already glossed inline.
            after = text[m.end(): m.end() + 2]
            if after.startswith(" ("):
                continue
            match = m
            break
        if not match:
            continue
        insertion = f"{term} ({gloss})"
        text = text[: match.start()] + insertion + text[match.end():]
        seen.add(term)
    return text, seen


def compress_stage(text: str, limit: int = STAGE_CHAR_LIMIT) -> str:
    text = " ".join(text.split())
    if len(text) <= limit:
        return text
    cut = text[:limit]
    # Break on a sentence if possible.
    for sep in (". ", "; ", ", "):
        i = cut.rfind(sep)
        if i >= int(limit * 0.55):
            return cut[: i + 1].strip()
    return cut.rsplit(" ", 1)[0].strip() + "."


def strip_code_fences(text: str) -> str:
    return _CODE_FENCE.sub(" (code omitted from the lecture) ", text)


def teach_command_families(text: str, taught: set[str]) -> tuple[str, set[str]]:
    """First time a command family appears, add a one-line teaching clause; later drop the token."""
    taught = set(taught)
    for token, lesson in COMMAND_FAMILIES:
        if token not in text:
            continue
        if token in taught:
            text = text.replace(token, "that same family of commands")
        else:
            text = text.replace(token, f"{token} ({lesson})", 1)
            text = text.replace(token, "that same family of commands")
            taught.add(token)
    return text, taught


def drop_duplicate_heading(narration: str, heading: str) -> str:
    h = humanize_title(heading).lower().strip()
    if not h:
        return narration
    # If the narration starts by restating the heading, skip that first sentence.
    first, _, rest = narration.partition(". ")
    if h and h in first.lower() and rest:
        return rest[0].upper() + rest[1:] if rest else narration
    return narration


def simple_jargon_hits(text: str) -> list[str]:
    low = text.lower()
    return [w for w in SIMPLE_JARGON if w in low]


def prepare_narration(
    text: str,
    *,
    depth: str,
    heading: str = "",
    seen_glossary: set[str] | None = None,
    taught_commands: set[str] | None = None,
    compress: bool = False,
) -> tuple[str, set[str], set[str]]:
    seen = set(seen_glossary or [])
    taught = set(taught_commands or [])
    text = strip_code_fences(text)
    text = summarize_tables(text)
    text = speak_symbols(text)
    if heading:
        text = drop_duplicate_heading(text, heading)
    text, taught = teach_command_families(text, taught)
    if compress:
        text = compress_stage(text)
    if depth == "simple":
        text, seen = apply_glossary(text, seen)
        # After glossing, still no jargon.
        for hit in simple_jargon_hits(text):
            text = re.sub(re.escape(hit), "this advanced idea", text, flags=re.I)
    text = speak_symbols(text)  # in case glossary introduced symbols
    text = _DOUBLE_PUNCT.sub("?", text)
    return text.strip(), seen, taught
