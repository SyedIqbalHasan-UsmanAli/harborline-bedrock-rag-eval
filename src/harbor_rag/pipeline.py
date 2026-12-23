"""End-to-end ask path: retrieve, generate, cite."""

from __future__ import annotations

import time

from harbor_rag.config import Settings
from harbor_rag.generate import generate_answer
from harbor_rag.index import LocalIndex
from harbor_rag.models import AskResult
from harbor_rag.providers.factory import Providers, build_providers
from harbor_rag.retrieval import retrieve


def load_index(settings: Settings) -> LocalIndex:
    index = LocalIndex.load(settings.index_dir)
    expected_mode = index.manifest.get("mode")
    if expected_mode and expected_mode != settings.mode:
        raise RuntimeError(
            f"Index was built in {expected_mode} mode, but the current mode is {settings.mode}. "
            "Run ingest again after switching modes."
        )
    return index


def ask(
    question: str,
    settings: Settings,
    providers: Providers | None = None,
    index: LocalIndex | None = None,
) -> AskResult:
    providers = providers or build_providers(settings)
    index = index or load_index(settings)

    started = time.perf_counter()
    retrieved, embed_usage = retrieve(question, index, settings, providers)
    retrieve_ms = (time.perf_counter() - started) * 1000

    gen_started = time.perf_counter()
    answer, citations, chat_usage, refused = generate_answer(
        question,
        retrieved,
        providers.chat,
        max_tokens=int(settings.get("generation", "max_tokens", default=700)),
        temperature=float(settings.get("generation", "temperature", default=0.1)),
    )
    generate_ms = (time.perf_counter() - gen_started) * 1000
    total_ms = (time.perf_counter() - started) * 1000

    return AskResult(
        question=question,
        answer=answer,
        citations=citations,
        retrieved=retrieved,
        mode=settings.mode,
        chat_model=providers.chat.model_id,
        latency_ms={
            "retrieve": round(retrieve_ms, 2),
            "generate": round(generate_ms, 2),
            "total": round(total_ms, 2),
        },
        usage=embed_usage.add(chat_usage),
        refused=refused,
    )
