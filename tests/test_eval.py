from harbor_rag.config import load_settings
from harbor_rag.eval.runner import compare_configs, run_eval
from harbor_rag.ingest import ingest
from harbor_rag.providers.factory import build_providers


def test_offline_eval_writes_report(indexed_settings):
    report = run_eval(indexed_settings)
    summary = report["summary"]
    assert summary["questions"] == 12
    assert summary["hit_rate"] >= 0.75
    assert summary["recall_at_k"] >= 0.7
    assert summary["must_include_pass_rate"] >= 0.75
    assert "faithfulness" in summary
    assert summary["latency_p50_ms"] >= 0
    assert summary["embed_tokens"] > 0
    markdown = indexed_settings.reports_dir / "latest-eval.md"
    assert markdown.exists()
    text = markdown.read_text(encoding="utf-8")
    assert "Hit rate" in text
    assert "Faithfulness" in text


def test_compare_two_configs(project_root):
    settings = load_settings(mode="offline", root=project_root)
    ingest(settings, build_providers(settings))
    comparison = compare_configs(
        str(project_root / "config" / "default.yaml"),
        str(project_root / "config" / "vector-only.yaml"),
        mode="offline",
    )
    assert comparison["left"]["summary"]["questions"] == 12
    assert comparison["right"]["summary"]["questions"] == 12
    assert comparison["left"]["summary"]["hit_rate"] >= comparison["right"]["summary"]["hit_rate"]
