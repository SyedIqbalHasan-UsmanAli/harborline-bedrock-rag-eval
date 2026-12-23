"""Run the golden set and optionally compare two configurations."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

from harbor_rag.config import Settings, load_settings
from harbor_rag.eval.judge import judge_answer
from harbor_rag.eval.metrics import average, hit_at_k, percentile, recall_at_k, reciprocal_rank, unique_docs
from harbor_rag.eval.report import render_comparison, utc_now, write_report
from harbor_rag.generate import generate_answer
from harbor_rag.models import Usage
from harbor_rag.pipeline import load_index
from harbor_rag.providers.factory import build_providers
from harbor_rag.retrieval import retrieve


def load_golden(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def run_eval(settings: Settings, name: str | None = None) -> dict[str, Any]:
    providers = build_providers(settings)
    index = load_index(settings)
    golden = load_golden(settings.golden_path)
    k = int(settings.get("eval", "k", default=settings.get("retrieval", "top_k", default=4)))

    cases: list[dict[str, Any]] = []
    totals = Usage()
    for case in golden["cases"]:
        started = time.perf_counter()
        retrieved, embed_usage = retrieve(case["question"], index, settings, providers)
        answer, citations, chat_usage, refused = generate_answer(
            case["question"],
            retrieved,
            providers.chat,
            max_tokens=int(settings.get("generation", "max_tokens", default=700)),
            temperature=float(settings.get("generation", "temperature", default=0.1)),
        )
        scores, judge_usage = judge_answer(case["question"], answer, retrieved, providers.judge)
        latency_ms = (time.perf_counter() - started) * 1000
        usage = embed_usage.add(chat_usage).add(judge_usage)
        totals = totals.add(usage)
        retrieved_docs = unique_docs([item.chunk.doc_id for item in retrieved])
        must_include = case.get("must_include") or []
        must_pass = all(token.lower() in answer.lower() for token in must_include)
        cases.append(
            {
                "id": case["id"],
                "question": case["question"],
                "relevant_docs": case["relevant_docs"],
                "retrieved_docs": retrieved_docs,
                "hit_at_k": hit_at_k(retrieved_docs, case["relevant_docs"]),
                "recall_at_k": recall_at_k(retrieved_docs, case["relevant_docs"]),
                "mrr": reciprocal_rank(retrieved_docs, case["relevant_docs"]),
                "faithfulness": scores["faithfulness"],
                "answer_relevance": scores["answer_relevance"],
                "judge_rationale": scores["rationale"],
                "must_include_pass": must_pass,
                "answer": answer,
                "citations": [item.to_dict() for item in citations],
                "refused": refused,
                "latency_ms": round(latency_ms, 2),
                "usage": usage.to_dict(),
            }
        )

    latencies = [case["latency_ms"] for case in cases]
    summary = {
        "questions": len(cases),
        "k": k,
        "hit_rate": average([case["hit_at_k"] for case in cases]),
        "recall_at_k": average([case["recall_at_k"] for case in cases]),
        "mrr": average([case["mrr"] for case in cases]),
        "faithfulness": average([float(case["faithfulness"]) for case in cases]),
        "answer_relevance": average([float(case["answer_relevance"]) for case in cases]),
        "must_include_pass_rate": average([1.0 if case["must_include_pass"] else 0.0 for case in cases]),
        "latency_p50_ms": percentile(latencies, 0.50),
        "latency_p95_ms": percentile(latencies, 0.95),
        "input_tokens": totals.input_tokens,
        "output_tokens": totals.output_tokens,
        "embed_tokens": totals.embed_tokens,
    }
    report = {
        "name": name or golden.get("name") or "eval",
        "generated_at": utc_now(),
        "mode": settings.mode,
        "config": str(settings.config_path),
        "chat_model": providers.chat.model_id,
        "embedding_model": providers.embedder.model_id,
        "summary": summary,
        "cases": cases,
    }
    stem = name or "latest-eval"
    md_path, json_path = write_report(report, settings.reports_dir, stem)
    report["report_markdown"] = str(md_path)
    report["report_json"] = str(json_path)
    return report


def compare_configs(left_path: str, right_path: str, mode: str | None = None) -> dict[str, Any]:
    left_settings = load_settings(left_path, mode=mode)
    right_settings = load_settings(right_path, mode=mode)
    left = run_eval(left_settings, name="compare-left")
    right = run_eval(right_settings, name="compare-right")
    comparison = {
        "generated_at": utc_now(),
        "left": left,
        "right": right,
    }
    md = render_comparison(comparison)
    path = left_settings.reports_dir / "latest-compare.md"
    path.write_text(md, encoding="utf-8")
    (left_settings.reports_dir / "latest-compare.json").write_text(
        json.dumps(comparison, indent=2), encoding="utf-8"
    )
    comparison["report_markdown"] = str(path)
    return comparison
