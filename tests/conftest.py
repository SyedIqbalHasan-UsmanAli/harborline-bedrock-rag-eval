from __future__ import annotations

from pathlib import Path

import pytest

from harbor_rag.config import load_settings
from harbor_rag.ingest import ingest
from harbor_rag.providers.factory import build_providers

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture()
def project_root() -> Path:
    return ROOT


@pytest.fixture()
def offline_settings(tmp_path, monkeypatch, project_root):
    monkeypatch.setenv("HARBOR_RAG_ROOT", str(project_root))
    monkeypatch.delenv("RAG_MODE", raising=False)
    monkeypatch.delenv("BEDROCK_ENABLED", raising=False)
    settings = load_settings(project_root / "config" / "default.yaml", mode="offline", root=project_root)
    settings.raw["paths"]["index"] = str(tmp_path / "index")
    settings.raw["paths"]["reports"] = str(tmp_path / "reports")
    return settings


@pytest.fixture()
def indexed_settings(offline_settings):
    ingest(offline_settings, build_providers(offline_settings))
    return offline_settings
