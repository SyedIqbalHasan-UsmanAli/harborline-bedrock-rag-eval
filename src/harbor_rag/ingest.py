"""Ingest markdown docs, chunk them, embed, and write the local index."""

from __future__ import annotations

from datetime import datetime, timezone

from harbor_rag.chunking import load_corpus
from harbor_rag.config import Settings
from harbor_rag.index import LocalIndex
from harbor_rag.models import Usage
from harbor_rag.providers.factory import Providers


def ingest(settings: Settings, providers: Providers) -> tuple[LocalIndex, Usage]:
    chunks = load_corpus(
        settings.corpus_dir,
        max_chars=int(settings.get("chunking", "max_chars", default=900)),
        overlap_chars=int(settings.get("chunking", "overlap_chars", default=140)),
    )
    if not chunks:
        raise RuntimeError(f"No markdown documents found in {settings.corpus_dir}")

    vectors, usage = providers.embedder.embed([chunk.text for chunk in chunks])
    index = LocalIndex(
        manifest={
            "created_at": datetime.now(timezone.utc).isoformat(),
            "mode": settings.mode,
            "embedding_model": providers.embedder.model_id,
            "dimensions": providers.embedder.dimensions,
            "chunk_count": len(chunks),
            "doc_count": len({chunk.doc_id for chunk in chunks}),
            "chunking": settings.raw["chunking"],
        },
        chunks=chunks,
        vectors=vectors,
    )
    index.save(settings.index_dir)
    return index, usage
