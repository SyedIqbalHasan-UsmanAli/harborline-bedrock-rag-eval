"""Small local web UI for asking questions and reading eval results."""

from __future__ import annotations

import json
from pathlib import Path

from flask import Flask, jsonify, render_template, request

from harbor_rag.config import Settings
from harbor_rag.eval.runner import run_eval
from harbor_rag.pipeline import ask, load_index


def create_app(settings: Settings) -> Flask:
    package_dir = Path(__file__).resolve().parent
    app = Flask(
        __name__,
        template_folder=str(package_dir / "templates"),
        static_folder=str(package_dir / "static"),
    )
    app.config["HARBOR_SETTINGS"] = settings

    @app.get("/favicon.ico")
    def favicon():
        return ("", 204)

    @app.get("/")
    def home():
        index_ready = (settings.index_dir / "manifest.json").exists()
        latest = settings.reports_dir / "latest-eval.md"
        latest_json = settings.reports_dir / "latest-eval.json"
        latest_summary = None
        if latest_json.exists():
            latest_summary = json.loads(latest_json.read_text(encoding="utf-8")).get("summary")
        return render_template(
            "index.html",
            mode=settings.mode,
            chat_model=settings.chat_model if settings.mode == "bedrock" else "mock-extractive-chat-v1",
            index_ready=index_ready,
            latest_report=latest.read_text(encoding="utf-8") if latest.exists() else "",
            latest_summary=latest_summary,
        )

    @app.get("/api/status")
    def status():
        manifest_path = settings.index_dir / "manifest.json"
        manifest = None
        if manifest_path.exists():
            manifest = load_index(settings).manifest
        return jsonify(
            {
                "mode": settings.mode,
                "index_ready": manifest is not None,
                "manifest": manifest,
                "chat_model": settings.chat_model if settings.mode == "bedrock" else "mock-extractive-chat-v1",
            }
        )

    @app.post("/api/ask")
    def api_ask():
        payload = request.get_json(silent=True) or {}
        question = str(payload.get("question") or "").strip()
        if not question:
            return jsonify({"error": "Question is required."}), 400
        try:
            result = ask(question, settings)
        except FileNotFoundError as exc:
            return jsonify({"error": str(exc)}), 400
        except Exception as exc:  # noqa: BLE001 - surface runtime errors to the local UI
            return jsonify({"error": str(exc)}), 500
        return jsonify(result.to_dict())

    @app.post("/api/eval")
    def api_eval():
        try:
            report = run_eval(settings)
        except FileNotFoundError as exc:
            return jsonify({"error": str(exc)}), 400
        except Exception as exc:  # noqa: BLE001
            return jsonify({"error": str(exc)}), 500
        markdown = Path(report["report_markdown"]).read_text(encoding="utf-8")
        return jsonify({"summary": report["summary"], "markdown": markdown, "report": report["report_markdown"]})

    @app.get("/api/eval/latest")
    def latest_eval():
        path = settings.reports_dir / "latest-eval.md"
        if not path.exists():
            return jsonify({"markdown": "", "available": False})
        return jsonify({"markdown": path.read_text(encoding="utf-8"), "available": True})

    return app
