"""Retrieval and aggregate helpers."""

from __future__ import annotations

from statistics import mean


def unique_docs(doc_ids: list[str]) -> list[str]:
    seen: list[str] = []
    for doc_id in doc_ids:
        if doc_id not in seen:
            seen.append(doc_id)
    return seen


def hit_at_k(retrieved_docs: list[str], relevant_docs: list[str]) -> float:
    retrieved = set(unique_docs(retrieved_docs))
    return 1.0 if retrieved & set(relevant_docs) else 0.0


def recall_at_k(retrieved_docs: list[str], relevant_docs: list[str]) -> float:
    if not relevant_docs:
        return 0.0
    retrieved = set(unique_docs(retrieved_docs))
    return len(retrieved & set(relevant_docs)) / len(set(relevant_docs))


def reciprocal_rank(retrieved_docs: list[str], relevant_docs: list[str]) -> float:
    relevant = set(relevant_docs)
    for rank, doc_id in enumerate(unique_docs(retrieved_docs), start=1):
        if doc_id in relevant:
            return 1.0 / rank
    return 0.0


def percentile(values: list[float], pct: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * pct
    low = int(rank)
    high = min(low + 1, len(ordered) - 1)
    weight = rank - low
    return ordered[low] * (1 - weight) + ordered[high] * weight


def average(values: list[float]) -> float:
    return mean(values) if values else 0.0
