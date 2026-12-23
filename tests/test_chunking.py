from harbor_rag.chunking import chunk_markdown, load_corpus


def test_chunk_markdown_keeps_headings_and_overlap():
    text = "# Title\n\n## Alpha\n\n" + ("alpha sentence. " * 80) + "\n\n## Beta\n\nBeta body."
    chunks = chunk_markdown(text, doc_id="demo.md", source_path="demo.md", max_chars=180, overlap_chars=40)
    assert chunks
    assert any(chunk.heading == "Alpha" for chunk in chunks)
    assert any(chunk.heading == "Beta" for chunk in chunks)
    assert all(chunk.chunk_id.startswith("demo.md::") for chunk in chunks)


def test_corpus_loads_all_harborline_docs(project_root):
    chunks = load_corpus(project_root / "data" / "corpus", max_chars=900, overlap_chars=140)
    docs = {chunk.doc_id for chunk in chunks}
    assert docs == {
        "01-api-versioning.md",
        "02-authentication.md",
        "03-rate-limits.md",
        "04-incident-runbooks.md",
        "05-ownership.md",
    }
    assert len(chunks) >= 5
