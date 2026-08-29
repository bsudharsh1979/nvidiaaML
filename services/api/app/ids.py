"""Deterministic content identifiers.

Modal containers are ephemeral. Random ids (uuid4) regenerate on every cold start
and break every open link ("unknown notebook"). We hash stable locators instead:

- artifacts: sha1(relative_path)
- spans:     sha1(artifact_id:locator:kind:seq)
- cells:     sha1(artifact_id:cell:index)
"""

from __future__ import annotations

import hashlib
import re

SHA1_RE = re.compile(r"^[0-9a-f]{40}$")

STALE_NOTEBOOK = (
    "Unknown notebook. Content ids are deterministic (sha1 of the file path). "
    "If you followed an old bookmark with a numeric or random id, this database "
    "was rebuilt and that link is stale — open the notebooks list and pick the "
    "file by name (filename lookup still works)."
)

STALE_SOURCE = (
    "Unknown source artifact. Ids are sha1(relative_path) and survive cold starts; "
    "numeric ids from an earlier schema do not. Try the filename, or reopen /sources."
)

STALE_SPAN = (
    "Unknown span. Span ids are sha1(artifact:locator:kind:seq). "
    "A rebuilt database invalidates old numeric ids — jump from a notebook cell instead."
)


def sha1_hex(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def artifact_id(relative_path: str) -> str:
    return sha1_hex(relative_path.replace("\\", "/"))


def cell_id(art_id: str, cell_index: int) -> str:
    return sha1_hex(f"{art_id}:cell:{int(cell_index)}")


def span_id(art_id: str, locator: str, kind: str, seq: int) -> str:
    return sha1_hex(f"{art_id}:{locator}:{kind}:{int(seq)}")


def looks_like_sha1(value: str) -> bool:
    return bool(SHA1_RE.match(value or ""))
