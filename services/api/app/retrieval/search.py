"""Hybrid search over source spans: lexical (BM25-lite) + semantic (embeddings) + metadata.

Kept dependency-free (pure Python + the stored JSON embeddings) so it runs on SQLite in the
offline demo. Tutor context retrieval prefers exact source evidence and avoids giant chunks.
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import SourceSpan
from .embeddings import cosine, get_embedding_provider, tokenize

# Common English words carry no topical signal; excluding them from the lexical query prevents
# off-topic questions from matching course spans purely on stopwords (BM25 max-normalization
# would otherwise inflate such matches).
STOPWORDS = {
    "the", "a", "an", "of", "to", "in", "on", "for", "and", "or", "is", "are", "was", "were",
    "be", "been", "it", "its", "this", "that", "these", "those", "with", "as", "at", "by",
    "from", "what", "which", "who", "how", "why", "when", "does", "do", "did", "can", "could",
    "would", "should", "i", "you", "we", "they", "he", "she", "them", "my", "your", "our",
    "about", "into", "than", "then", "there", "here", "have", "has", "had", "will", "not",
}


@dataclass
class SearchHit:
    span: SourceSpan
    score: float
    lexical: float
    semantic: float


def _bm25_lite(query_tokens: list[str], spans: list[SourceSpan]) -> dict[int, float]:
    """A compact BM25 over the (small) course corpus computed on the fly."""
    k1, b = 1.5, 0.75
    docs = {s.id: tokenize(s.text) for s in spans}
    if not docs:
        return {}
    avgdl = sum(len(d) for d in docs.values()) / max(1, len(docs))
    df: Counter = Counter()
    for toks in docs.values():
        for t in set(toks):
            df[t] += 1
    n = len(docs)
    scores: dict[int, float] = {}
    q = set(query_tokens) - STOPWORDS
    for sid, toks in docs.items():
        tf = Counter(toks)
        dl = len(toks) or 1
        score = 0.0
        for term in q:
            if term not in tf:
                continue
            idf = math.log(1 + (n - df[term] + 0.5) / (df[term] + 0.5))
            denom = tf[term] + k1 * (1 - b + b * dl / avgdl)
            score += idf * (tf[term] * (k1 + 1)) / denom
        scores[sid] = score
    return scores


def hybrid_search(
    db: Session,
    query: str,
    *,
    course_id: int | None = None,
    kinds: list[str] | None = None,
    limit: int = 8,
    semantic_weight: float = 0.55,
) -> list[SearchHit]:
    stmt = select(SourceSpan)
    if course_id is not None:
        stmt = stmt.where(SourceSpan.course_id == course_id)
    if kinds:
        stmt = stmt.where(SourceSpan.kind.in_(kinds))
    spans = list(db.scalars(stmt))
    if not spans:
        return []

    q_tokens = tokenize(query)
    lexical = _bm25_lite(q_tokens, spans)
    max_lex = max(lexical.values()) if lexical else 0.0

    provider = get_embedding_provider()
    q_vec = provider.embed(query)

    hits: list[SearchHit] = []
    for s in spans:
        lex = (lexical.get(s.id, 0.0) / max_lex) if max_lex > 0 else 0.0
        sem = cosine(q_vec, s.embedding) if s.embedding else 0.0
        sem = (sem + 1) / 2  # map cosine [-1,1] -> [0,1]
        score = semantic_weight * sem + (1 - semantic_weight) * lex
        hits.append(SearchHit(span=s, score=score, lexical=lex, semantic=sem))

    hits.sort(key=lambda h: h.score, reverse=True)
    return hits[:limit]
