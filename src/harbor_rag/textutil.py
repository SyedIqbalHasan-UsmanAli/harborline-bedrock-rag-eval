"""Token helpers shared by chunking, mock embeddings, BM25, and judges."""

from __future__ import annotations

import math
import re
from collections import Counter

TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9._:-]*", re.IGNORECASE)
STOPWORDS = {
    "a",
    "an",
    "the",
    "and",
    "or",
    "of",
    "to",
    "in",
    "on",
    "for",
    "is",
    "are",
    "was",
    "be",
    "by",
    "with",
    "as",
    "at",
    "from",
    "that",
    "this",
    "it",
    "its",
    "do",
    "does",
    "how",
    "what",
    "when",
    "which",
    "who",
    "should",
    "must",
    "can",
}


def tokenize(text: str, drop_stopwords: bool = False) -> list[str]:
    tokens = [match.group(0).lower() for match in TOKEN_RE.finditer(text)]
    if drop_stopwords:
        return [token for token in tokens if token not in STOPWORDS]
    return tokens


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, math.ceil(len(text) / 4))


def l2_normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    if norm == 0:
        return vector
    return [value / norm for value in vector]


def cosine(left: list[float], right: list[float]) -> float:
    if not left or not right or len(left) != len(right):
        return 0.0
    return sum(a * b for a, b in zip(left, right))


def overlap_ratio(left: str, right: str) -> float:
    left_tokens = set(tokenize(left, drop_stopwords=True))
    right_tokens = set(tokenize(right, drop_stopwords=True))
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / len(left_tokens)


def term_counts(text: str) -> Counter[str]:
    return Counter(tokenize(text, drop_stopwords=True))
