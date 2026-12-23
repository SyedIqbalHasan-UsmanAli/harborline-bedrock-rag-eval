# Later improvements

The sample implements a complete local RAG and evaluation loop. The items below are the natural next steps. They are documented here so you can add them deliberately, after the baseline report is familiar.

## Amazon Bedrock Knowledge Bases

Today the pipeline chunks markdown, embeds with Titan or the offline mock, and stores vectors in `data/index/`. A Knowledge Base would own ingest, chunking, embeddings, and retrieval.

A practical migration path:

1. Keep the same Harborline corpus and golden questions.
2. Create a Knowledge Base that points at an S3 prefix of those documents.
3. Replace `retrieve()` with `bedrock-agent-runtime` `Retrieve`, and keep the current generate + citation + eval loop.
4. Compare hit rate and faithfulness against the local hybrid index before you retire it.

Watch for differences in chunking, metadata, and citation shape. Do not swap the retriever and the generator in the same change.

## Metadata and ACL filtering

The corpus already has document ids and headings. A production assistant also needs tenant, environment, and audience filters.

Add metadata at ingest time, for example `audience=internal` or `api_family=payments`. Apply the filter after candidate retrieval and before generation. Then add golden questions that must not return a document the caller is not allowed to see.

ACL bugs are silent if you only measure average hit rate. Add at least one negative test: a question whose relevant document is out of scope, and assert that the assistant refuses or cites only allowed sources.

## Guardrails

Bedrock Guardrails can sit on the Converse call: denied topics, PII filters, and grounding checks. Start with a guardrail that blocks requests for live credentials or production secrets, even though this corpus does not contain real secrets.

Evaluate guardrails separately from retrieval. A blocked answer can look like a faithfulness failure if the report does not record the guardrail action.

## CI regression gates

The offline eval is already deterministic enough to gate a pull request. A first gate can be:

- `hit_rate >= 0.75`
- `recall_at_k >= 0.70`
- `must_include_pass_rate >= 0.70`

Fail the build when a retrieval or prompt change drops below the baseline. Keep Bedrock evals out of the default CI job so forks and local clones do not need credentials or spend. Run Bedrock evals on a schedule, or on a protected branch, and store the report as an artifact.

## Other experiments worth doing

- Keyword-only vs vector-only vs hybrid, using the comparison command
- Local rerank vs Bedrock Rerank, after the baseline is stable
- A harder golden set with paraphrases that do not reuse document headings
- Citation precision: did the cited chunk actually contain the claimed fact?
