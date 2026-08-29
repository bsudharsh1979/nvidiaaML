# Source grounding & retrieval

The NVIDIA course files are the primary source of truth. Course explanations must be traceable to
a slide/page, notebook, cell, code, or stored output.

## Hybrid retrieval
`app/retrieval/search.py` combines:
- **Lexical (BM25-lite)** computed over the focused course corpus, with English stopwords removed
  from the query so off-topic questions don't match on filler words.
- **Semantic** cosine similarity over stored span embeddings.

Score = `0.55·semantic + 0.45·lexical` (tunable). Retrieval prefers exact source evidence and
returns small, focused spans rather than giant chunks.

## Embeddings
`app/retrieval/embeddings.py` provides a deterministic **offline hashing embedding** (unigram +
bigram feature hashing, L2-normalized) so search works with zero network/keys. Set
`EMBEDDING_PROVIDER=openai` to use `text-embedding-3-small` instead. Embeddings are cached in the
DB and only recomputed when source content changes.

## Grounded answering
`app/tutor/service.py`:
1. Detect intent and (alias-driven) concepts.
2. Retrieve source spans; keep only those with a real lexical signal above a relevance floor.
3. If nothing is supported in **Course Mode**, respond *"This is not established by the supplied
   course material."* — never fabricate.
4. Compose the answer from concept explanations (at the requested depth) plus a quoted course
   snippet, attaching citations. For OpenAI/NIM providers, the same context is passed with strict
   grounding instructions.

## Why not send the whole course to the LLM?
Cost and quality. We retrieve and cache instead (spec §73). The offline provider composes directly
from retrieved evidence, so answers are reproducible and fully traceable.
