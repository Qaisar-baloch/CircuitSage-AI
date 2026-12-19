"""Model-filtered BM25/semantic retrieval with reciprocal-rank fusion."""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Callable, Iterable

from circuitsage.rag.models import EvidenceChunk, RetrievalResult

SemanticRetriever = Callable[[str, tuple[EvidenceChunk, ...], int], Iterable[str]]
TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9._+-]*", re.IGNORECASE)


def tokenize(text: str) -> list[str]:
    return [token.lower() for token in TOKEN_RE.findall(text)]


def _bm25(query: str, chunks: tuple[EvidenceChunk, ...], *, k1: float = 1.5, b: float = 0.75) -> list[str]:
    query_tokens = set(tokenize(query))
    corpus = [tokenize(chunk.text) for chunk in chunks]
    if not query_tokens or not corpus:
        return []
    doc_freq = Counter(token for document in corpus for token in set(document))
    average_length = sum(map(len, corpus)) / len(corpus) or 1
    scored: list[tuple[float, int, str]] = []
    for index, (chunk, terms) in enumerate(zip(chunks, corpus)):
        frequencies = Counter(terms)
        score = 0.0
        for term in query_tokens:
            if frequencies[term] == 0:
                continue
            idf = math.log(1 + (len(corpus) - doc_freq[term] + 0.5) / (doc_freq[term] + 0.5))
            tf = frequencies[term]
            score += idf * tf * (k1 + 1) / (tf + k1 * (1 - b + b * len(terms) / average_length))
        scored.append((score, index, chunk.chunk_id))
    return [chunk_id for score, _, chunk_id in sorted(scored, reverse=True) if score > 0]


def reciprocal_rank_fusion(rankings: Iterable[Iterable[str]], *, k: int = 60) -> list[str]:
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, identifier in enumerate(ranking, start=1):
            scores[identifier] = scores.get(identifier, 0.0) + 1 / (k + rank)
    return sorted(scores, key=lambda identifier: (-scores[identifier], identifier))


def retrieve(
    query: str,
    chunks: Iterable[EvidenceChunk],
    *,
    model: str | None = None,
    limit: int = 5,
    semantic_retriever: SemanticRetriever | None = None,
) -> RetrievalResult:
    if limit <= 0:
        raise ValueError("limit must be positive")
    all_chunks = tuple(chunks)
    if model:
        exact = tuple(chunk for chunk in all_chunks if chunk.document.model == model)
        if not exact:
            has_other_models = any(chunk.document.model for chunk in all_chunks)
            warning = ("model_mismatch",) if has_other_models else ("no_model_specific_source",)
            return RetrievalResult((), "abstained", warning)
        candidates = exact
    else:
        candidates = all_chunks

    keyword_ids = _bm25(query, candidates)
    if semantic_retriever is None:
        ordered_ids = keyword_ids
        mode = "keyword_only"
        warnings = ("semantic_index_not_configured",)
    else:
        semantic_ids = list(semantic_retriever(query, candidates, limit))
        ordered_ids = reciprocal_rank_fusion((keyword_ids, semantic_ids))
        mode = "hybrid"
        warnings = ()
    by_id = {chunk.chunk_id: chunk for chunk in candidates}
    results = tuple(by_id[item] for item in ordered_ids if item in by_id)[:limit]
    if not results:
        warnings += ("no_relevant_evidence",)
    return RetrievalResult(results, mode, warnings)
