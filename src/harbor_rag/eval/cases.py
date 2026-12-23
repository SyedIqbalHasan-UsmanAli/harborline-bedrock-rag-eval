"""Load eval cases from evals/*.yaml (or a golden JSON file)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml


def load_eval_file(path: Path) -> dict[str, Any]:
    """Parse one YAML or JSON eval file. Expects a mapping with a `cases` list."""
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".yaml", ".yml"}:
        data = yaml.safe_load(text)
    else:
        data = json.loads(text)
    if not isinstance(data, dict) or not isinstance(data.get("cases"), list):
        raise ValueError(f"{path} must be a mapping with a 'cases' list")
    return data


def load_evals_dir(directory: Path) -> list[dict[str, Any]]:
    """Load every YAML eval file in `directory`, sorted by filename."""
    paths = sorted(directory.glob("*.yaml")) + sorted(directory.glob("*.yml"))
    return [load_eval_file(path) for path in paths]
