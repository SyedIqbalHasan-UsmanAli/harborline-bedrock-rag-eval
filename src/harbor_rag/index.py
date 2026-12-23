"""File-backed local index: chunk metadata plus embedding vectors."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from harbor_rag.models import Chunk


@dataclass
class LocalIndex:
    manifest: dict[str, Any]
    chunks: list[Chunk]
    vectors: list[list[float]]

    def save(self, index_dir: Path) -> None:
        index_dir.mkdir(parents=True, exist_ok=True)
        (index_dir / "manifest.json").write_text(json.dumps(self.manifest, indent=2), encoding="utf-8")
        with (index_dir / "chunks.jsonl").open("w", encoding="utf-8") as handle:
            for chunk in self.chunks:
                handle.write(json.dumps(chunk.to_dict()) + "\n")
        (index_dir / "vectors.json").write_text(json.dumps(self.vectors), encoding="utf-8")

    @classmethod
    def load(cls, index_dir: Path) -> LocalIndex:
        manifest_path = index_dir / "manifest.json"
        chunks_path = index_dir / "chunks.jsonl"
        vectors_path = index_dir / "vectors.json"
        if not manifest_path.exists() or not chunks_path.exists() or not vectors_path.exists():
            raise FileNotFoundError(
                f"No index found in {index_dir}. Run `harbor-rag ingest` first."
            )
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        chunks = [
            Chunk.from_dict(json.loads(line))
            for line in chunks_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        ]
        vectors = json.loads(vectors_path.read_text(encoding="utf-8"))
        if len(chunks) != len(vectors):
            raise ValueError("Index is corrupt: chunk count does not match vector count.")
        return cls(manifest=manifest, chunks=chunks, vectors=vectors)
