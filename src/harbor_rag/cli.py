"""Command-line interface for ingest, ask, eval, compare, and the local UI."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from harbor_rag.config import load_settings
from harbor_rag.eval.runner import compare_configs, run_eval
from harbor_rag.ingest import ingest
from harbor_rag.pipeline import ask
from harbor_rag.providers.factory import build_providers


def _add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--config", default=None, help="Path to a YAML config file.")
    parser.add_argument(
        "--mode",
        choices=["offline", "bedrock"],
        default=None,
        help="offline (default) or bedrock. Bedrock must be explicit.",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="harbor-rag",
        description="Harborline RAG + evaluation learning sample.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    ingest_p = sub.add_parser("ingest", help="Chunk, embed, and write the local index.")
    _add_common(ingest_p)

    ask_p = sub.add_parser("ask", help="Ask a question against the local index.")
    _add_common(ask_p)
    ask_p.add_argument("question", help="Question to ask.")
    ask_p.add_argument("--json", action="store_true", help="Print the full JSON result.")

    eval_p = sub.add_parser("eval", help="Run the golden question set and write a report.")
    _add_common(eval_p)
    eval_p.add_argument(
        "--compare",
        nargs=2,
        metavar=("LEFT", "RIGHT"),
        help="Compare two config files on the same golden set.",
    )

    serve_p = sub.add_parser("serve", help="Start the local web UI.")
    _add_common(serve_p)
    serve_p.add_argument("--host", default="127.0.0.1")
    serve_p.add_argument("--port", type=int, default=8080)

    status_p = sub.add_parser("status", help="Show mode, index, and config.")
    _add_common(status_p)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "eval" and args.compare:
        comparison = compare_configs(args.compare[0], args.compare[1], mode=args.mode)
        print(Path(comparison["report_markdown"]).read_text(encoding="utf-8"))
        print(f"Wrote {comparison['report_markdown']}")
        return 0

    settings = load_settings(args.config, mode=args.mode)

    if args.command == "ingest":
        providers = build_providers(settings)
        index, usage = ingest(settings, providers)
        print(
            f"Indexed {index.manifest['chunk_count']} chunks from "
            f"{index.manifest['doc_count']} documents "
            f"({settings.mode}, {providers.embedder.model_id})."
        )
        print(f"Embed tokens: {usage.embed_tokens}")
        print(f"Index: {settings.index_dir}")
        return 0

    if args.command == "ask":
        result = ask(args.question, settings)
        if args.json:
            print(json.dumps(result.to_dict(), indent=2))
            return 0
        print(result.answer)
        print()
        if result.citations:
            print("Citations:")
            for citation in result.citations:
                print(f"  [{citation.label}] {citation.doc_id} · {citation.heading}")
        print()
        print("Retrieved:")
        for item in result.retrieved:
            print(
                f"  {item.rank}. {item.chunk.doc_id} · {item.chunk.heading} "
                f"(score={item.score:.4f}, {item.retriever})"
            )
        print()
        print(
            f"mode={result.mode} model={result.chat_model} "
            f"latency_ms={result.latency_ms['total']} "
            f"tokens_in={result.usage.input_tokens} tokens_out={result.usage.output_tokens}"
        )
        return 0

    if args.command == "eval":
        report = run_eval(settings)
        print(Path(report["report_markdown"]).read_text(encoding="utf-8"))
        print(f"Wrote {report['report_markdown']}")
        return 0

    if args.command == "serve":
        from harbor_rag.web import create_app

        app = create_app(settings)
        print(f"Harbor RAG UI on http://{args.host}:{args.port} ({settings.mode} mode)")
        app.run(host=args.host, port=args.port, debug=False)
        return 0

    if args.command == "status":
        print(f"mode: {settings.mode}")
        print(f"config: {settings.config_path}")
        print(f"region: {settings.region}")
        print(f"chat model: {settings.chat_model}")
        print(f"embedding model: {settings.embedding_model}")
        manifest = settings.index_dir / "manifest.json"
        if manifest.exists():
            print(f"index: {manifest}")
            print(manifest.read_text(encoding="utf-8"))
        else:
            print("index: missing (run harbor-rag ingest)")
        return 0

    parser.error(f"Unknown command {args.command}")
    return 2


if __name__ == "__main__":
    sys.exit(main())
