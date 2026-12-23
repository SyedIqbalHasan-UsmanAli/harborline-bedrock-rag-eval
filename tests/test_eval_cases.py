from harbor_rag.eval.cases import load_eval_file, load_evals_dir


def test_sample_retrieval_yaml_loads(project_root):
    suite = load_eval_file(project_root / "evals" / "sample_retrieval.yaml")
    assert suite["name"] == "sample_retrieval"
    assert len(suite["cases"]) == 1
    case = suite["cases"][0]
    assert case["id"] == "sample-auth"
    assert "02-authentication.md" in case["relevant_docs"]


def test_load_evals_dir_finds_sample(project_root):
    suites = load_evals_dir(project_root / "evals")
    names = {suite["name"] for suite in suites}
    assert "sample_retrieval" in names
