from harbor_rag.cli import main
from harbor_rag.web import create_app


def test_cli_ingest_ask_eval(offline_settings, monkeypatch, capsys):
    monkeypatch.setenv("HARBOR_RAG_ROOT", str(offline_settings.root))
    # CLI uses default index path under the project root.
    assert main(["ingest", "--mode", "offline"]) == 0
    assert main(["ask", "--mode", "offline", "Who owns the Payments API?"]) == 0
    captured = capsys.readouterr()
    assert "Ledger Guild" in captured.out
    assert main(["eval", "--mode", "offline"]) == 0
    captured = capsys.readouterr()
    assert "Hit rate" in captured.out


def test_web_ask_and_eval(indexed_settings):
    app = create_app(indexed_settings)
    client = app.test_client()
    home = client.get("/")
    assert home.status_code == 200
    assert b"Internal knowledge assistant" in home.data

    ask = client.post("/api/ask", json={"question": "Who owns the Payments API?"})
    assert ask.status_code == 200
    payload = ask.get_json()
    assert "Ledger Guild" in payload["answer"]
    assert payload["citations"]
    assert payload["retrieved"]

    empty = client.post("/api/ask", json={"question": ""})
    assert empty.status_code == 400

    ev = client.post("/api/eval")
    assert ev.status_code == 200
    body = ev.get_json()
    assert body["summary"]["questions"] == 12
    assert "Hit rate" in body["markdown"]
    assert client.get("/favicon.ico").status_code == 204
