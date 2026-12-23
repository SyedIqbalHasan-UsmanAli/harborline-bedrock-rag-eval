"""Locate the project root so CLI commands work from any working directory."""

from __future__ import annotations

import os
from pathlib import Path


def find_root(start: Path | None = None) -> Path:
    env = os.environ.get("HARBOR_RAG_ROOT")
    if env:
        return Path(env).expanduser().resolve()

    candidates: list[Path] = []
    if start is not None:
        candidates.append(start.resolve())
    candidates.append(Path.cwd().resolve())
    candidates.append(Path(__file__).resolve())

    seen: set[Path] = set()
    for candidate in candidates:
        for path in [candidate, *candidate.parents]:
            if path in seen:
                continue
            seen.add(path)
            if (path / "pyproject.toml").exists() and (path / "data" / "corpus").exists():
                return path
    return Path.cwd().resolve()
