"""Shared data structures for ingest, retrieval, generation, and evaluation."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class Usage:
    input_tokens: int = 0
    output_tokens: int = 0
    embed_tokens: int = 0

    def add(self, other: Usage) -> Usage:
        return Usage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            embed_tokens=self.embed_tokens + other.embed_tokens,
        )

    def to_dict(self) -> dict[str, int]:
        return asdict(self)


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    title: str
    heading: str
    text: str
    source_path: str
    start_char: int
    end_char: int
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Chunk:
        return cls(**data)


@dataclass
class RetrievedChunk:
    chunk: Chunk
    score: float
    rank: int
    keyword_score: float = 0.0
    vector_score: float = 0.0
    rerank_score: float | None = None
    retriever: str = "hybrid"

    def to_dict(self) -> dict[str, Any]:
        payload = self.chunk.to_dict()
        payload.update(
            {
                "score": round(self.score, 6),
                "rank": self.rank,
                "keyword_score": round(self.keyword_score, 6),
                "vector_score": round(self.vector_score, 6),
                "rerank_score": None if self.rerank_score is None else round(self.rerank_score, 6),
                "retriever": self.retriever,
            }
        )
        return payload


@dataclass
class Citation:
    label: str
    chunk_id: str
    doc_id: str
    title: str
    heading: str
    excerpt: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AskResult:
    question: str
    answer: str
    citations: list[Citation]
    retrieved: list[RetrievedChunk]
    mode: str
    chat_model: str
    latency_ms: dict[str, float]
    usage: Usage
    refused: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "question": self.question,
            "answer": self.answer,
            "citations": [item.to_dict() for item in self.citations],
            "retrieved": [item.to_dict() for item in self.retrieved],
            "mode": self.mode,
            "chat_model": self.chat_model,
            "latency_ms": self.latency_ms,
            "usage": self.usage.to_dict(),
            "refused": self.refused,
        }
