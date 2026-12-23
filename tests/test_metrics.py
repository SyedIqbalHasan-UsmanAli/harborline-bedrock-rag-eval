from harbor_rag.eval.metrics import hit_at_k, recall_at_k, reciprocal_rank


def test_retrieval_metrics():
    retrieved = ["03-rate-limits.md", "05-ownership.md", "02-authentication.md"]
    relevant = ["05-ownership.md"]
    assert hit_at_k(retrieved, relevant) == 1.0
    assert recall_at_k(retrieved, relevant) == 1.0
    assert reciprocal_rank(retrieved, relevant) == 0.5

    missed = ["01-api-versioning.md"]
    assert hit_at_k(missed, relevant) == 0.0
    assert recall_at_k(["02-authentication.md"], ["02-authentication.md", "04-incident-runbooks.md"]) == 0.5
