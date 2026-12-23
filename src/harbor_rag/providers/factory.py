"""Build embedder, chat, judge, and reranker implementations for the active mode."""

from __future__ import annotations

from dataclasses import dataclass

from harbor_rag.config import Settings
from harbor_rag.providers.base import ChatModel, Embedder, Reranker
from harbor_rag.providers.mock import MockChatModel, MockEmbedder, MockReranker


@dataclass
class Providers:
    embedder: Embedder
    chat: ChatModel
    judge: ChatModel
    reranker: Reranker | None


def build_providers(settings: Settings) -> Providers:
    rerank_enabled = bool(settings.get("retrieval", "rerank", default=False))
    rerank_backend = str(settings.get("retrieval", "rerank_backend", default="local"))

    if settings.mode == "offline":
        reranker: Reranker | None = MockReranker() if rerank_enabled else None
        return Providers(
            embedder=MockEmbedder(dimensions=256),
            chat=MockChatModel(),
            judge=MockChatModel(),
            reranker=reranker,
        )

    from harbor_rag.providers.bedrock import BedrockChatModel, BedrockEmbedder, BedrockReranker
    from harbor_rag.providers.mock import MockReranker as LocalReranker

    reranker = None
    if rerank_enabled and rerank_backend == "bedrock":
        reranker = BedrockReranker(settings.rerank_model, settings.region)
    elif rerank_enabled:
        reranker = LocalReranker()

    return Providers(
        embedder=BedrockEmbedder(settings.embedding_model, settings.embedding_dimensions, settings.region),
        chat=BedrockChatModel(settings.chat_model, settings.region),
        judge=BedrockChatModel(settings.judge_model, settings.region),
        reranker=reranker,
    )
