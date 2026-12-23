# Harborline RAG + evaluation sample

A small, hands-on retrieval-augmented generation (RAG) project for learning Amazon Bedrock by running a complete path: ingest, retrieve, generate with citations, then evaluate.

The use case is an internal knowledge assistant for **Harborline**, a fictional enterprise API platform. The corpus is original markdown covering API versioning, authentication, rate limits, incident runbooks, and ownership. Nothing here is copied from a vendor handbook.

The project defaults to **offline mock mode**. You can ingest, ask, evaluate, run tests, and open the local UI with no AWS account and no spend. Bedrock mode is opt-in.

## What you will learn

- How documents become chunks, embeddings, and a local vector index
- Why hybrid search (keyword + vector) and an optional rerank step exist
- How to ground a chat model and return citations
- How to measure a RAG system with a golden set, retrieval metrics, and LLM-as-a-judge scores
- How to compare two configurations before you keep a change
- How the same pipeline maps onto Amazon Bedrock Converse, Titan embeddings, and optional Rerank

## Architecture

```text
Markdown corpus
    -> heading-aware chunking
    -> embeddings (mock hash vectors, or Titan Text Embeddings V2 via InvokeModel)
    -> file-backed local index (chunks.jsonl + vectors.json)

Question
    -> BM25 keyword search
    -> vector search
    -> reciprocal rank fusion (hybrid)
    -> optional rerank (local overlap, or Bedrock Rerank)
    -> Converse chat model (or offline extractive mock)
    -> answer + citations [S1], [S2], ...

Golden questions
    -> hit rate / recall@k / MRR
    -> faithfulness + answer relevance
    -> latency + token usage
    -> markdown report, plus a two-config comparison
```

The local index is intentional. You can study retrieval without standing up a paid vector database. Bedrock Knowledge Bases are documented as a later extension.

## Repository layout

```text
config/                      model and retriever profiles (no AWS keys)
data/corpus/                 fictional Harborline markdown docs
data/eval/golden.json        default golden set for `harbor-rag eval`
evals/                       extra YAML eval cases (browseable sample included)
src/harbor_rag/              pipeline, retrieval, eval runners, CLI, web UI
tests/                       offline tests
docs/EXTENSIONS.md           Knowledge Bases, ACLs, guardrails, CI gates
```

## Learning plan

Work through this in four short sessions. Each session ends with something you can inspect.

### Session 1 — Run the path offline

1. Create a virtual environment and install the package.
2. Ingest the corpus, ask two or three questions, and open the local UI.
3. Read one retrieved chunk next to the answer and check that the citation points at the same document.

You should be able to explain, in your own words, what was stored in `data/index/` and why the answer includes `[S1]`.

### Session 2 — Read retrieval, then change one lever

1. Read `src/harbor_rag/chunking.py`, `retrieval.py`, and `providers/mock.py`.
2. Change `chunking.max_chars` or turn rerank off in `config/default.yaml`.
3. Re-ingest and ask the same questions. Note which chunks moved.

The point of this session is to see that RAG quality is often a retrieval problem before it is a generation problem.

### Session 3 — Evaluate, then compare

1. Run `harbor-rag eval` and read `reports/latest-eval.md`.
2. Compare the default hybrid profile with vector-only search.
3. Add one golden question of your own, including `relevant_docs` and `must_include`.

Keep a change only if the report moves in the direction you care about. A higher hit rate with worse faithfulness is not automatically a win.

### Session 4 — Switch to Bedrock, then pick one extension

1. Enable model access, attach the IAM permissions below, and set `RAG_MODE=bedrock`.
2. Re-ingest, because Titan embeddings are not interchangeable with the offline mock vectors.
3. Re-run ask and eval. Compare latency, token usage, and judge scores with the offline report.
4. Choose one item from `docs/EXTENSIONS.md`. Do not start all four at once.

## Run offline

Python 3.11 or newer is enough. The sample is light enough for a 16 GB Apple Silicon Mac. It does not download local LLMs or train models.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

harbor-rag ingest
harbor-rag ask "Who owns the Payments API?"
harbor-rag eval
harbor-rag serve
```

Then open [http://127.0.0.1:8080](http://127.0.0.1:8080).

Useful variants:

```bash
harbor-rag status
harbor-rag ask --json "What is the default sustained rate limit for the partner tier?"
harbor-rag eval --compare config/default.yaml config/vector-only.yaml
pytest
```

`harbor-rag eval` reads `data/eval/golden.json`. Additional YAML cases live in `evals/` (see `evals/sample_retrieval.yaml`) so you can browse a small case file in the tree without AWS credentials.

Offline mode uses deterministic hashed embeddings, BM25, a local overlap reranker, and an extractive answerer. The numbers are stable enough for tests. They are not a substitute for Bedrock quality.

## Switch to Amazon Bedrock

Bedrock mode uses the standard AWS credential chain: environment variables, a shared profile, or IAM Identity Center. Do not put access keys in this repository.

1. Install the Bedrock extra:

```bash
pip install -e ".[bedrock,dev]"
```

2. Confirm credentials and Region:

```bash
export AWS_REGION=us-east-1
export AWS_PROFILE=your-profile   # or use the default profile / env keys
aws sts get-caller-identity
```

3. In the Amazon Bedrock console, enable access to:

- `amazon.titan-embed-text-v2:0` for embeddings
- `amazon.nova-lite-v1:0` for answers
- `amazon.nova-micro-v1:0` for the judge
- `cohere.rerank-v3-5:0` only if you set `retrieval.rerank_backend: bedrock`

Model IDs are configurable in `config/default.yaml` or with `HARBOR_EMBED_MODEL`, `HARBOR_CHAT_MODEL`, and `HARBOR_JUDGE_MODEL`. If your Region prefers a geo inference profile, set the chat model to `us.amazon.nova-lite-v1:0` or the matching `eu.` / `apac.` ID from the model card.

4. Re-ingest and run with Bedrock explicitly enabled:

```bash
export RAG_MODE=bedrock
harbor-rag ingest
harbor-rag ask "Who owns the Payments API?"
harbor-rag eval
```

Or pass `--mode bedrock` on each command.

### APIs used

| Step | API | Default model |
| --- | --- | --- |
| Embed chunks and queries | `InvokeModel` on `bedrock-runtime` | `amazon.titan-embed-text-v2:0` |
| Generate answers and judge scores | `Converse` on `bedrock-runtime` | `amazon.nova-lite-v1:0` / `amazon.nova-micro-v1:0` |
| Optional rerank | `Rerank` on `bedrock-agent-runtime` | `cohere.rerank-v3-5:0` |

Titan Text Embeddings V2 returns 1,024-dimensional vectors by default. This sample requests that size and stores the vectors locally.

### IAM permissions

Converse is authorized by `bedrock:InvokeModel`. A minimal starting policy:

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "InvokeEmbeddingAndChat",
      "Effect": "Allow",
      "Action": ["bedrock:InvokeModel"],
      "Resource": [
        "arn:aws:bedrock:us-east-1::foundation-model/amazon.titan-embed-text-v2:0",
        "arn:aws:bedrock:us-east-1::foundation-model/amazon.nova-lite-v1:0",
        "arn:aws:bedrock:us-east-1::foundation-model/amazon.nova-micro-v1:0"
      ]
    },
    {
      "Sid": "InferenceProfiles",
      "Effect": "Allow",
      "Action": [
        "bedrock:GetInferenceProfile",
        "bedrock:ListInferenceProfiles"
      ],
      "Resource": "*"
    }
  ]
}
```

If you enable Bedrock rerank, add `bedrock:Rerank` on `*` and `bedrock:InvokeModel` on the rerank model ARN. Cohere models can also require Marketplace subscription permissions. The default sample uses the local reranker, so those extra permissions are optional.

Tighten the Region and model ARNs to match your account. `AmazonBedrockFullAccess` works for a personal lab and is broader than this sample needs.

### Cost warning

Bedrock mode spends money. Ingest embeds every chunk. Each question embeds the query and calls a chat model. Evaluation repeats that for every golden question and adds a judge call. A compare run doubles the eval. Start with the 12-question golden set, watch token usage in the report, and set an AWS Budget before you leave eval running. Offline mode is the right default for development.

This repository does not create AWS resources.

## How to read the eval report

`harbor-rag eval` writes `reports/latest-eval.md` and `reports/latest-eval.json`.

| Metric | Meaning |
| --- | --- |
| Hit rate@k | Share of questions where at least one relevant document is in the top k |
| Recall@k | Share of relevant documents recovered in the top k |
| MRR | How high the first relevant document ranks |
| Faithfulness | Judge score for whether the answer stays inside the retrieved context |
| Answer relevance | Judge score for whether the answer addresses the question |
| Must-include pass rate | Cheap string check from the golden set; a smoke test, not a judge |
| Latency p50 / p95 | End-to-end retrieve + generate + judge time |
| Token usage | Embed, input, and output tokens across the run |

Read a low hit rate as a retrieval miss. Read high hit rate with low faithfulness as a generation or citation problem. Read high faithfulness with low relevance as an answer that stayed safe and still missed the question.

`harbor-rag eval --compare config/default.yaml config/vector-only.yaml` writes `reports/latest-compare.md`. Positive quality deltas mean the right-hand config scored higher. Negative latency deltas mean it was faster.

In offline mode the judge is a token-overlap heuristic. Use it to learn the report shape. Use Bedrock mode when you want a real LLM judge.

## Improvement ideas

The core path is implemented. Later work is documented in [docs/EXTENSIONS.md](docs/EXTENSIONS.md):

- Replace the local index with Amazon Bedrock Knowledge Bases
- Add metadata and ACL filtering before retrieval
- Attach Bedrock Guardrails to generation
- Turn the eval report into a CI regression gate

Other useful experiments: change `top_k`, compare keyword-only vs hybrid, switch the chat model, add harder golden questions, and inspect failures where the right document was retrieved but the answer still missed a required fact.

## Tests

```bash
pytest
```

The suite runs entirely offline. It covers chunking, deterministic mock embeddings, retrieval, citations, evaluation, the CLI, and the local UI.
