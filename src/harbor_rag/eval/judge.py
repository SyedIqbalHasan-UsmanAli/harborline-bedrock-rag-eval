"""LLM-as-a-judge scoring for faithfulness and answer relevance."""

from __future__ import annotations

import json
import re

from harbor_rag.models import RetrievedChunk, Usage
from harbor_rag.providers.base import ChatModel

JUDGE_SYSTEM = """You are an evaluation judge for a retrieval-augmented assistant.
Score the answer on two axes from 0 to 1:
- faithfulness: the answer is supported by the provided context and does not invent facts.
- answer_relevance: the answer addresses the question.
Return only JSON with keys faithfulness, answer_relevance, and rationale."""


def judge_answer(
    question: str,
    answer: str,
    chunks: list[RetrievedChunk],
    judge: ChatModel,
) -> tuple[dict[str, float | str], Usage]:
    context = "\n\n".join(item.chunk.text for item in chunks)
    user = f"Question: {question}\nAnswer: {answer}\nContext: {context}"
    raw, usage = judge.complete(JUDGE_SYSTEM, user, max_tokens=300, temperature=0.0)
    parsed = _parse_scores(raw)
    return parsed, usage


def _parse_scores(raw: str) -> dict[str, float | str]:
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    payload = {}
    if match:
        try:
            payload = json.loads(match.group(0))
        except json.JSONDecodeError:
            payload = {}
    faithfulness = _clamp(payload.get("faithfulness", 0.0))
    relevance = _clamp(payload.get("answer_relevance", 0.0))
    rationale = str(payload.get("rationale") or raw.strip()[:240])
    return {
        "faithfulness": faithfulness,
        "answer_relevance": relevance,
        "rationale": rationale,
    }


def _clamp(value: object) -> float:
    try:
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0.0
    return max(0.0, min(1.0, number))
