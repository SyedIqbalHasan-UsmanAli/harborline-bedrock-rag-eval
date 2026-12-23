"""Load YAML configuration and apply environment overrides."""

from __future__ import annotations

import os
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from harbor_rag.paths import find_root

DEFAULT_CONFIG = "config/default.yaml"


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = deepcopy(base)
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _deep_merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def resolve_mode(explicit: str | None, configured: str | None) -> str:
    """Offline is the default. Bedrock runs only when explicitly enabled."""
    raw = (
        explicit
        or os.environ.get("RAG_MODE")
        or ("bedrock" if os.environ.get("BEDROCK_ENABLED", "").lower() in {"1", "true", "yes"} else None)
        or configured
        or "offline"
    )
    mode = raw.strip().lower()
    if mode in {"offline", "mock"}:
        return "offline"
    if mode in {"bedrock", "aws"}:
        return "bedrock"
    raise ValueError(f"Unknown mode {raw!r}. Use 'offline' or 'bedrock'.")


def _resolve_path(root: Path, value: str) -> Path:
    path = Path(value)
    return path if path.is_absolute() else root / path


@dataclass
class Settings:
    root: Path
    raw: dict[str, Any]
    mode: str
    config_path: Path

    @property
    def region(self) -> str:
        return os.environ.get("AWS_REGION") or os.environ.get("AWS_DEFAULT_REGION") or self.raw["aws"]["region"]

    @property
    def embedding_model(self) -> str:
        return os.environ.get("HARBOR_EMBED_MODEL") or self.raw["models"]["embedding"]

    @property
    def embedding_dimensions(self) -> int:
        return int(self.raw["models"]["embedding_dimensions"])

    @property
    def chat_model(self) -> str:
        return os.environ.get("HARBOR_CHAT_MODEL") or self.raw["models"]["chat"]

    @property
    def judge_model(self) -> str:
        return os.environ.get("HARBOR_JUDGE_MODEL") or self.raw["models"]["judge"]

    @property
    def rerank_model(self) -> str:
        return self.raw["models"]["rerank"]

    @property
    def corpus_dir(self) -> Path:
        return _resolve_path(self.root, self.raw["paths"]["corpus"])

    @property
    def index_dir(self) -> Path:
        return _resolve_path(self.root, self.raw["paths"]["index"])

    @property
    def reports_dir(self) -> Path:
        return _resolve_path(self.root, self.raw["paths"]["reports"])

    @property
    def golden_path(self) -> Path:
        return _resolve_path(self.root, self.raw["eval"]["golden_path"])

    def get(self, *keys: str, default: Any = None) -> Any:
        node: Any = self.raw
        for key in keys:
            if not isinstance(node, dict) or key not in node:
                return default
            node = node[key]
        return node


def load_settings(
    config_path: str | Path | None = None,
    mode: str | None = None,
    root: Path | None = None,
) -> Settings:
    project_root = root or find_root()
    path = Path(config_path) if config_path else project_root / DEFAULT_CONFIG
    if not path.is_absolute():
        path = (project_root / path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    with path.open(encoding="utf-8") as handle:
        loaded = yaml.safe_load(handle) or {}

    default_path = project_root / DEFAULT_CONFIG
    if path != default_path.resolve() and default_path.exists():
        with default_path.open(encoding="utf-8") as handle:
            defaults = yaml.safe_load(handle) or {}
        loaded = _deep_merge(defaults, loaded)

    resolved_mode = resolve_mode(mode, loaded.get("mode"))
    loaded["mode"] = resolved_mode
    return Settings(root=project_root, raw=loaded, mode=resolved_mode, config_path=path)
