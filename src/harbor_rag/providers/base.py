"""Provider protocols used by ingest, retrieval, generation, and eval."""

from __future__ import annotations

from typing import Protocol

from harbor_rag.models import RetrievedChunk, Usage


class Embedder(Protocol):
    model_id: str
    dimensions: int

    def embed(self, texts: list[str]) -> tuple[list[list[float]], Usage]:
        ...


class ChatModel(Protocol):
    model_id: str

    def complete(self, system: str, user: str, *, max_tokens: int, temperature: float) -> tuple[str, Usage]:
        ...


class Reranker(Protocol):
    name: str

    def rerank(self, query: str, candidates: list[RetrievedChunk], top_k: int) -> list[RetrievedChunk]:
        ...
