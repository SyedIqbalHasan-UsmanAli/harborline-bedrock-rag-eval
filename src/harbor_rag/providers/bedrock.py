"""Amazon Bedrock providers using boto3 and the standard AWS credential chain."""

from __future__ import annotations

import json
import time
from typing import Any

from harbor_rag.models import RetrievedChunk, Usage
from harbor_rag.textutil import estimate_tokens

RETRYABLE = {
    "ThrottlingException",
    "TooManyRequestsException",
    "ServiceUnavailableException",
    "ModelTimeoutException",
    "InternalServerException",
}


def _client(service: str, region: str):
    try:
        import boto3
    except ImportError as exc:
        raise RuntimeError(
            "Bedrock mode requires boto3. Install it with: pip install -e '.[bedrock]'"
        ) from exc
    return boto3.client(service, region_name=region)


def _with_retry(fn, attempts: int = 4):
    delay = 1.0
    last_error: Exception | None = None
    for _ in range(attempts):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - boto3 raises client errors dynamically
            last_error = exc
            code = getattr(exc, "response", {}).get("Error", {}).get("Code", "")
            if code not in RETRYABLE:
                raise
            time.sleep(delay)
            delay *= 2
    assert last_error is not None
    raise last_error


class BedrockEmbedder:
    """Titan Text Embeddings V2 via InvokeModel."""

    def __init__(self, model_id: str, dimensions: int, region: str) -> None:
        self.model_id = model_id
        self.dimensions = dimensions
        self.region = region
        self._runtime = _client("bedrock-runtime", region)

    def embed(self, texts: list[str]) -> tuple[list[list[float]], Usage]:
        vectors: list[list[float]] = []
        tokens = 0
        for text in texts:
            body = {
                "inputText": text,
                "dimensions": self.dimensions,
                "normalize": True,
            }
            response = _with_retry(
                lambda payload=body: self._runtime.invoke_model(
                    modelId=self.model_id,
                    body=json.dumps(payload),
                    contentType="application/json",
                    accept="application/json",
                )
            )
            payload = json.loads(response["body"].read())
            vectors.append(payload["embedding"])
            tokens += int(payload.get("inputTextTokenCount") or estimate_tokens(text))
        return vectors, Usage(embed_tokens=tokens)


class BedrockChatModel:
    """Chat and judge calls via the Converse API."""

    def __init__(self, model_id: str, region: str) -> None:
        self.model_id = model_id
        self.region = region
        self._runtime = _client("bedrock-runtime", region)

    def complete(self, system: str, user: str, *, max_tokens: int, temperature: float) -> tuple[str, Usage]:
        response = _with_retry(
            lambda: self._runtime.converse(
                modelId=self.model_id,
                system=[{"text": system}],
                messages=[{"role": "user", "content": [{"text": user}]}],
                inferenceConfig={"maxTokens": max_tokens, "temperature": temperature},
            )
        )
        text = _converse_text(response)
        usage_block = response.get("usage") or {}
        usage = Usage(
            input_tokens=int(usage_block.get("inputTokens") or estimate_tokens(system) + estimate_tokens(user)),
            output_tokens=int(usage_block.get("outputTokens") or estimate_tokens(text)),
        )
        return text, usage


class BedrockReranker:
    """Optional Bedrock Rerank API through bedrock-agent-runtime."""

    name = "bedrock"

    def __init__(self, model_id: str, region: str) -> None:
        self.model_id = model_id
        self.region = region
        self._runtime = _client("bedrock-agent-runtime", region)

    def rerank(self, query: str, candidates: list[RetrievedChunk], top_k: int) -> list[RetrievedChunk]:
        if not candidates:
            return []
        sources = [
            {
                "type": "INLINE",
                "inlineDocumentSource": {
                    "type": "TEXT",
                    "textDocument": {"text": item.chunk.text},
                },
            }
            for item in candidates
        ]
        model_arn = f"arn:aws:bedrock:{self.region}::foundation-model/{self.model_id}"
        response = _with_retry(
            lambda: self._runtime.rerank(
                queries=[{"type": "TEXT", "textQuery": {"text": query}}],
                sources=sources,
                rerankingConfiguration={
                    "type": "BEDROCK_RERANKING_MODEL",
                    "bedrockRerankingConfiguration": {
                        "modelConfiguration": {"modelArn": model_arn},
                        "numberOfResults": min(top_k, len(candidates)),
                    },
                },
            )
        )
        reranked: list[RetrievedChunk] = []
        for rank, result in enumerate(response.get("results") or [], start=1):
            original = candidates[int(result["index"])]
            score = float(result.get("relevanceScore") or 0.0)
            reranked.append(
                RetrievedChunk(
                    chunk=original.chunk,
                    score=score,
                    rank=rank,
                    keyword_score=original.keyword_score,
                    vector_score=original.vector_score,
                    rerank_score=score,
                    retriever=original.retriever,
                )
            )
        return reranked


def _converse_text(response: dict[str, Any]) -> str:
    content = (((response.get("output") or {}).get("message") or {}).get("content")) or []
    parts = [block.get("text", "") for block in content if isinstance(block, dict)]
    return "\n".join(part for part in parts if part).strip()
