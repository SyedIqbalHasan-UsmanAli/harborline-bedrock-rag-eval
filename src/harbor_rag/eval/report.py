"""Write a readable markdown evaluation report plus a JSON sidecar."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def write_report(report: dict[str, Any], reports_dir: Path, stem: str) -> tuple[Path, Path]:
    reports_dir.mkdir(parents=True, exist_ok=True)
    json_path = reports_dir / f"{stem}.json"
    md_path = reports_dir / f"{stem}.md"
    json_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    md_path.write_text(render_markdown(report), encoding="utf-8")
    return md_path, json_path


def render_markdown(report: dict[str, Any]) -> str:
    summary = report["summary"]
    lines = [
        f"# Harbor RAG evaluation: {report['name']}",
        "",
        f"- Generated: {report['generated_at']}",
        f"- Mode: `{report['mode']}`",
        f"- Config: `{report['config']}`",
        f"- Chat model: `{report['chat_model']}`",
        f"- Embedding model: `{report['embedding_model']}`",
        f"- Questions: {summary['questions']}",
        "",
        "## Summary",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Hit rate@{summary['k']} | {summary['hit_rate']:.3f} |",
        f"| Recall@{summary['k']} | {summary['recall_at_k']:.3f} |",
        f"| MRR | {summary['mrr']:.3f} |",
        f"| Faithfulness | {summary['faithfulness']:.3f} |",
        f"| Answer relevance | {summary['answer_relevance']:.3f} |",
        f"| Must-include pass rate | {summary['must_include_pass_rate']:.3f} |",
        f"| Latency p50 (ms) | {summary['latency_p50_ms']:.1f} |",
        f"| Latency p95 (ms) | {summary['latency_p95_ms']:.1f} |",
        f"| Input tokens | {summary['input_tokens']} |",
        f"| Output tokens | {summary['output_tokens']} |",
        f"| Embed tokens | {summary['embed_tokens']} |",
        "",
        "## How to read this",
        "",
        "- Hit rate is the share of questions where at least one relevant document appears in the top k.",
        "- Recall@k is the share of relevant documents recovered in the top k.",
        "- Faithfulness asks whether the answer stays inside the retrieved context.",
        "- Answer relevance asks whether the answer addresses the question.",
        "- Must-include is a cheap string check from the golden set. It is a smoke test, not a substitute for the judge.",
        "",
        "## Per-question results",
        "",
    ]
    for case in report["cases"]:
        lines.extend(
            [
                f"### {case['id']}: {case['question']}",
                "",
                f"- Hit: {case['hit_at_k']:.0f} · Recall: {case['recall_at_k']:.2f} · MRR: {case['mrr']:.2f}",
                f"- Faithfulness: {case['faithfulness']:.2f} · Relevance: {case['answer_relevance']:.2f}",
                f"- Retrieved docs: {', '.join(case['retrieved_docs']) or '(none)'}",
                f"- Latency: {case['latency_ms']:.1f} ms",
                f"- Answer: {case['answer']}",
                "",
            ]
        )
    return "\n".join(lines).rstrip() + "\n"


def render_comparison(comparison: dict[str, Any]) -> str:
    left = comparison["left"]["summary"]
    right = comparison["right"]["summary"]
    lines = [
        "# Harbor RAG configuration comparison",
        "",
        f"- Generated: {comparison['generated_at']}",
        f"- Left: `{comparison['left']['config']}` ({comparison['left']['mode']})",
        f"- Right: `{comparison['right']['config']}` ({comparison['right']['mode']})",
        "",
        "| Metric | Left | Right | Delta (right - left) |",
        "| --- | --- | --- | --- |",
    ]
    keys = [
        ("hit_rate", "Hit rate"),
        ("recall_at_k", "Recall@k"),
        ("mrr", "MRR"),
        ("faithfulness", "Faithfulness"),
        ("answer_relevance", "Answer relevance"),
        ("must_include_pass_rate", "Must-include pass rate"),
        ("latency_p50_ms", "Latency p50 ms"),
        ("latency_p95_ms", "Latency p95 ms"),
    ]
    for key, label in keys:
        delta = right[key] - left[key]
        lines.append(f"| {label} | {left[key]:.3f} | {right[key]:.3f} | {delta:+.3f} |")
    lines.extend(
        [
            "",
            "A positive quality delta means the right-hand configuration scored higher.",
            "A negative latency delta means the right-hand configuration was faster.",
            "",
        ]
    )
    return "\n".join(lines)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()
