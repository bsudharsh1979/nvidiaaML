"""Embedding providers.

The default is a deterministic, offline hashing embedding so hybrid search works with zero
API keys and zero network. It is intentionally simple (feature hashing over token n-grams with
L2 normalization) — good enough for grounded retrieval over a focused course corpus, and fully
reproducible. Swap in a real provider by setting EMBEDDING_PROVIDER=openai.
"""
from __future__ import annotations

import hashlib
import math
import re
from abc import ABC, abstractmethod

from ..config import settings

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


class EmbeddingProvider(ABC):
    dim: int

    @abstractmethod
    def embed(self, text: str) -> list[float]: ...

    def embed_many(self, texts: list[str]) -> list[list[float]]:
        return [self.embed(t) for t in texts]


class LocalHashingEmbedding(EmbeddingProvider):
    """Feature-hashing embedding with unigrams + bigrams. Deterministic and dependency-free."""

    def __init__(self, dim: int | None = None) -> None:
        self.dim = dim or settings.embedding_dim

    def _hash(self, token: str) -> tuple[int, float]:
        h = hashlib.md5(token.encode("utf-8")).digest()
        idx = int.from_bytes(h[:4], "little") % self.dim
        sign = 1.0 if h[4] & 1 else -1.0
        return idx, sign

    def embed(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        toks = tokenize(text)
        if not toks:
            return vec
        grams = list(toks)
        grams += [f"{a}_{b}" for a, b in zip(toks, toks[1:])]
        for g in grams:
            idx, sign = self._hash(g)
            vec[idx] += sign
        norm = math.sqrt(sum(v * v for v in vec))
        if norm > 0:
            vec = [v / norm for v in vec]
        return vec


class OpenAIEmbedding(EmbeddingProvider):
    def __init__(self) -> None:
        self.dim = 1536
        self.model = "text-embedding-3-small"

    def embed(self, text: str) -> list[float]:
        import httpx

        resp = httpx.post(
            f"{settings.openai_base_url}/embeddings",
            headers={"Authorization": f"Bearer {settings.openai_api_key}"},
            json={"model": self.model, "input": text[:8000]},
            timeout=30,
        )
        resp.raise_for_status()
        return resp.json()["data"][0]["embedding"]


def get_embedding_provider() -> EmbeddingProvider:
    if settings.embedding_provider == "openai" and settings.openai_api_key:
        return OpenAIEmbedding()
    return LocalHashingEmbedding()


def cosine(a: list[float] | None, b: list[float] | None) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    # Vectors from providers above are already normalized; guard anyway.
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)
