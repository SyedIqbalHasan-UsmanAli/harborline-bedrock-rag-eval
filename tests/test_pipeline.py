from harbor_rag.config import resolve_mode
from harbor_rag.pipeline import ask
from harbor_rag.providers.mock import MockEmbedder


def test_default_mode_is_offline(monkeypatch):
    monkeypatch.delenv("RAG_MODE", raising=False)
    monkeypatch.delenv("BEDROCK_ENABLED", raising=False)
    assert resolve_mode(None, "offline") == "offline"
    assert resolve_mode(None, None) == "offline"


def test_mock_embeddings_are_deterministic():
    embedder = MockEmbedder()
    first, _ = embedder.embed(["Harborline rate limits"])
    second, _ = embedder.embed(["Harborline rate limits"])
    assert first == second
    other, _ = embedder.embed(["Payments API ownership"])
    assert first != other


def test_ask_returns_citations_for_ownership_question(indexed_settings):
    result = ask("Who owns the Payments API?", indexed_settings)
    assert result.mode == "offline"
    assert result.retrieved
    assert any(item.chunk.doc_id == "05-ownership.md" for item in result.retrieved)
    assert "Ledger Guild" in result.answer
    assert "02-authentication.md |" not in result.answer
    assert result.citations
    assert result.citations[0].doc_id


def test_ask_rate_limit_question(indexed_settings):
    result = ask("What is the default sustained rate limit for the partner tier?", indexed_settings)
    assert any(item.chunk.doc_id == "03-rate-limits.md" for item in result.retrieved)
    assert "120" in result.answer


def test_ask_authentication_question(indexed_settings):
    result = ask("How do production services authenticate to Harborline APIs?", indexed_settings)
    assert any(item.chunk.doc_id == "02-authentication.md" for item in result.retrieved)
    assert "client credentials" in result.answer.lower()
    assert "bearer" in result.answer.lower()
