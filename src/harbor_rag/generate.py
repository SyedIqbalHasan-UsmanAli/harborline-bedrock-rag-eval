"""Grounded answer generation and citation parsing."""

from __future__ import annotations

import re

from harbor_rag.models import Citation, RetrievedChunk, Usage
from harbor_rag.providers.base import ChatModel

CITATION_RE = re.compile(r"\[S(\d+)\]")

SYSTEM_PROMPT = """You are the Harborline internal knowledge assistant.
Answer only from the numbered sources. If the sources do not contain the answer, say you do not have that in the Harborline docs.
Cite every factual claim with source labels such as [S1] or [S2].
Keep the answer concise and operational. Do not invent owners, limits, headers, or runbook steps."""


def format_sources(chunks: list[RetrievedChunk]) -> str:
    blocks = []
    for index, item in enumerate(chunks, start=1):
        blocks.append(
            f"[S{index}] {item.chunk.doc_id} | {item.chunk.heading}\n{item.chunk.text}"
        )
    return "\n\n".join(blocks)


def build_user_prompt(question: str, chunks: list[RetrievedChunk]) -> str:
    return (
        f"Question: {question}\n\n"
        f"Sources:\n{format_sources(chunks)}\n\n"
        "Write the answer with citations."
    )


def parse_citations(answer: str, chunks: list[RetrievedChunk]) -> list[Citation]:
    citations: list[Citation] = []
    seen: set[int] = set()
    for match in CITATION_RE.finditer(answer):
        number = int(match.group(1))
        if number in seen or number < 1 or number > len(chunks):
            continue
        seen.add(number)
        item = chunks[number - 1]
        excerpt = item.chunk.text.strip().replace("\n", " ")
        citations.append(
            Citation(
                label=f"S{number}",
                chunk_id=item.chunk.chunk_id,
                doc_id=item.chunk.doc_id,
                title=item.chunk.title,
                heading=item.chunk.heading,
                excerpt=excerpt[:240],
            )
        )
    if not citations:
        for index, item in enumerate(chunks[:2], start=1):
            excerpt = item.chunk.text.strip().replace("\n", " ")
            citations.append(
                Citation(
                    label=f"S{index}",
                    chunk_id=item.chunk.chunk_id,
                    doc_id=item.chunk.doc_id,
                    title=item.chunk.title,
                    heading=item.chunk.heading,
                    excerpt=excerpt[:240],
                )
            )
    return citations


def generate_answer(
    question: str,
    chunks: list[RetrievedChunk],
    chat: ChatModel,
    *,
    max_tokens: int,
    temperature: float,
) -> tuple[str, list[Citation], Usage, bool]:
    if not chunks:
        answer = "I do not have that in the Harborline docs."
        return answer, [], Usage(), True

    user_prompt = build_user_prompt(question, chunks)
    answer, usage = chat.complete(
        SYSTEM_PROMPT,
        user_prompt,
        max_tokens=max_tokens,
        temperature=temperature,
    )
    refused = "do not have that in the harborline docs" in answer.lower()
    citations = [] if refused else parse_citations(answer, chunks)
    return answer, citations, usage, refused
