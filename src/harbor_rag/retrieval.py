"""Hybrid retrieval: BM25 keyword search, vector search, RRF fusion, optional rerank."""

from __future__ import annotations

import math
from collections import Counter

from harbor_rag.config import Settings
from harbor_rag.index import LocalIndex
from harbor_rag.models import RetrievedChunk, Usage
from harbor_rag.providers.factory import Providers
from harbor_rag.textutil import cosine, tokenize


class BM25:
    def __init__(self, corpus_tokens: list[list[str]], k1: float = 1.5, b: float = 0.75) -> None:
        self.k1 = k1
        self.b = b
        self.corpus_tokens = corpus_tokens
        self.doc_len = [len(tokens) or 1 for tokens in corpus_tokens]
        self.avgdl = sum(self.doc_len) / max(len(self.doc_len), 1)
        self.doc_freq: Counter[str] = Counter()
        for tokens in corpus_tokens:
            self.doc_freq.update(set(tokens))
        self.n_docs = len(corpus_tokens)

    def score(self, query: str) -> list[float]:
        query_tokens = tokenize(query, drop_stopwords=True)
        scores = [0.0] * self.n_docs
        for term in query_tokens:
            df = self.doc_freq.get(term, 0)
            if df == 0:
                continue
            idf = math.log(1 + (self.n_docs - df + 0.5) / (df + 0.5))
            for index, tokens in enumerate(self.corpus_tokens):
                freq = tokens.count(term)
                if not freq:
                    continue
                denom = freq + self.k1 * (1 - self.b + self.b * self.doc_len[index] / self.avgdl)
                scores[index] += idf * (freq * (self.k1 + 1) / denom)
        return scores


def _rank_indices(scores: list[float], limit: int) -> list[int]:
    ranked = sorted(range(len(scores)), key=lambda idx: scores[idx], reverse=True)
    return [idx for idx in ranked[:limit] if scores[idx] > 0] or ranked[:limit]


def _rrf(rank_lists: list[list[int]], weights: list[float], k: int) -> dict[int, float]:
    fused: dict[int, float] = {}
    for ranks, weight in zip(rank_lists, weights):
        if weight <= 0:
            continue
        for rank, idx in enumerate(ranks, start=1):
            fused[idx] = fused.get(idx, 0.0) + weight * (1.0 / (k + rank))
    return fused


def retrieve(
    question: str,
    index: LocalIndex,
    settings: Settings,
    providers: Providers,
) -> tuple[list[RetrievedChunk], Usage]:
    top_k = int(settings.get("retrieval", "top_k", default=4))
    candidate_k = int(settings.get("retrieval", "candidate_k", default=12))
    hybrid = bool(settings.get("retrieval", "hybrid", default=True))
    keyword_weight = float(settings.get("retrieval", "keyword_weight", default=1.0))
    vector_weight = float(settings.get("retrieval", "vector_weight", default=1.0))
    rrf_k = int(settings.get("retrieval", "rrf_k", default=60))

    bm25 = BM25([tokenize(chunk.text, drop_stopwords=True) for chunk in index.chunks])
    keyword_scores = bm25.score(question)
    keyword_ranked = _rank_indices(keyword_scores, candidate_k)

    query_vectors, usage = providers.embedder.embed([question])
    query_vector = query_vectors[0]
    if len(query_vector) != len(index.vectors[0]):
        raise ValueError(
            "Query embedding dimension does not match the index. "
            "Re-run ingest after changing mode or embedding model."
        )
    vector_scores = [cosine(query_vector, vector) for vector in index.vectors]
    vector_ranked = _rank_indices(vector_scores, candidate_k)

    use_keyword = hybrid or (keyword_weight > 0 and vector_weight <= 0)
    use_vector = hybrid or (vector_weight > 0 and keyword_weight <= 0)
    if hybrid:
        fused = _rrf(
            [keyword_ranked, vector_ranked],
            [keyword_weight, vector_weight],
            rrf_k,
        )
        retriever = "hybrid"
    elif use_keyword and not use_vector:
        fused = {idx: keyword_scores[idx] for idx in keyword_ranked}
        retriever = "keyword"
    else:
        fused = {idx: vector_scores[idx] for idx in vector_ranked}
        retriever = "vector"

    ordered = sorted(fused.items(), key=lambda item: item[1], reverse=True)[:candidate_k]
    candidates = [
        RetrievedChunk(
            chunk=index.chunks[idx],
            score=score,
            rank=rank,
            keyword_score=keyword_scores[idx],
            vector_score=vector_scores[idx],
            retriever=retriever,
        )
        for rank, (idx, score) in enumerate(ordered, start=1)
    ]

    if providers.reranker is not None:
        candidates = providers.reranker.rerank(question, candidates, top_k)
    else:
        candidates = candidates[:top_k]
        for rank, item in enumerate(candidates, start=1):
            item.rank = rank
    return candidates, usage
