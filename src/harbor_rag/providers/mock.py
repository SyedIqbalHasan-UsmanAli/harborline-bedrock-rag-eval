"""Deterministic offline stand-ins for embeddings, chat, and rerank."""

from __future__ import annotations

import hashlib
import re

from harbor_rag.models import RetrievedChunk, Usage
from harbor_rag.textutil import estimate_tokens, l2_normalize, overlap_ratio, tokenize

SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")


class MockEmbedder:
    """Hashed bag-of-words embeddings. Same text always yields the same vector."""

    def __init__(self, dimensions: int = 256) -> None:
        self.model_id = "mock-hash-embed-v1"
        self.dimensions = dimensions

    def embed(self, texts: list[str]) -> tuple[list[list[float]], Usage]:
        vectors = [self._embed_one(text) for text in texts]
        tokens = sum(estimate_tokens(text) for text in texts)
        return vectors, Usage(embed_tokens=tokens)

    def _embed_one(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = tokenize(text)
        grams = tokens + [f"{left}_{right}" for left, right in zip(tokens, tokens[1:])]
        for gram in grams:
            digest = hashlib.sha256(gram.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "little") % self.dimensions
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vector[index] += sign
        return l2_normalize(vector)


class MockChatModel:
    """Extractive answers grounded in retrieved context, with citation labels."""

    def __init__(self) -> None:
        self.model_id = "mock-extractive-chat-v1"

    def complete(self, system: str, user: str, *, max_tokens: int, temperature: float) -> tuple[str, Usage]:
        del temperature
        if "faithfulness" in system.lower() or "answer relevance" in system.lower() or "judge" in system.lower():
            text = _mock_judge(user)
        else:
            text = _mock_answer(user)
        if estimate_tokens(text) > max_tokens:
            text = text[: max_tokens * 4]
        usage = Usage(input_tokens=estimate_tokens(system) + estimate_tokens(user), output_tokens=estimate_tokens(text))
        return text, usage


class MockReranker:
    name = "local"

    def rerank(self, query: str, candidates: list[RetrievedChunk], top_k: int) -> list[RetrievedChunk]:
        rescored: list[RetrievedChunk] = []
        for item in candidates:
            heading_bonus = 0.35 if overlap_ratio(query, item.chunk.heading) > 0 else 0.0
            if any(token in item.chunk.heading.lower() for token in tokenize(query, drop_stopwords=True)):
                heading_bonus += 0.2
            lexical = overlap_ratio(query, item.chunk.text)
            score = (0.55 * lexical) + (0.30 * item.score) + (0.15 * item.keyword_score) + heading_bonus
            rescored.append(
                RetrievedChunk(
                    chunk=item.chunk,
                    score=score,
                    rank=item.rank,
                    keyword_score=item.keyword_score,
                    vector_score=item.vector_score,
                    rerank_score=score,
                    retriever=item.retriever,
                )
            )
        rescored.sort(key=lambda item: item.score, reverse=True)
        trimmed = rescored[:top_k]
        for rank, item in enumerate(trimmed, start=1):
            item.rank = rank
        return trimmed


def _parse_sources(user: str) -> list[tuple[str, str]]:
    sources: list[tuple[str, str]] = []
    current_label = None
    current_lines: list[str] = []
    for line in user.splitlines():
        if line.startswith("[S") and "]" in line:
            if current_label is not None:
                sources.append((current_label, "\n".join(current_lines).strip()))
            current_label = line.split("]", 1)[0] + "]"
            current_lines = []
        elif current_label is not None:
            if line.strip() == "Write the answer with citations.":
                break
            current_lines.append(line)
    if current_label is not None:
        sources.append((current_label, "\n".join(current_lines).strip()))
    return sources


def _candidate_sentences(text: str) -> list[str]:
    candidates: list[str] = []
    table_headers: list[str] = []
    for raw in text.splitlines():
        line = raw.strip().lstrip("#").strip()
        if not line or set(line) <= {"|", "-", ":", " "}:
            continue
        if line.startswith("|"):
            cells = [cell.strip() for cell in line.strip("|").split("|")]
            cells = [cell for cell in cells if cell]
            if not cells or all(set(cell) <= {"-"} for cell in cells):
                continue
            if not table_headers:
                table_headers = cells
                continue
            labeled = []
            for header, cell in zip(table_headers, cells):
                labeled.append(f"{header} {cell}")
            line = "; ".join(labeled) + "."
        else:
            table_headers = []
        pieces = [line] if len(line) < 280 else SENTENCE_RE.split(line)
        for piece in pieces:
            sentence = piece.strip(" -")
            if len(sentence) >= 24 and not sentence.lower().startswith("these runbooks are fictional"):
                candidates.append(sentence)
    # Preserve order while dropping duplicates.
    seen: set[str] = set()
    unique: list[str] = []
    for sentence in candidates:
        if sentence not in seen:
            seen.add(sentence)
            unique.append(sentence)
    return unique


def _sentence_score(question: str, sentence: str) -> float:
    query_tokens = set(tokenize(question, drop_stopwords=True))
    sentence_tokens = set(tokenize(sentence, drop_stopwords=True))
    if not query_tokens or not sentence_tokens:
        return 0.0
    overlap = len(query_tokens & sentence_tokens) / len(query_tokens)
    bonus = 0.0
    lowered = sentence.lower()
    for token in query_tokens:
        if token in lowered:
            bonus += 0.04
    if any(char.isdigit() for char in sentence) and any(
        word in question.lower() for word in ("limit", "long", "window", "how", "what")
    ):
        bonus += 0.08
    if lowered.startswith(("this note", "this fictional", "harborline is a fictional", "these runbooks")):
        bonus -= 0.45
    if any(marker in lowered for marker in ("client credentials", "bearer", "oauth", "harbor-version", "fail closed")):
        bonus += 0.12
    return overlap + bonus


def _mock_answer(user: str) -> str:
    question = ""
    for line in user.splitlines():
        if line.lower().startswith("question:"):
            question = line.split(":", 1)[1].strip()
            break
    sources = _parse_sources(user)
    if not sources:
        return "I do not have that in the Harborline docs."

    ranked: list[tuple[float, int, str, str]] = []
    sentences_by_label: dict[str, list[str]] = {}
    for source_rank, (label, text) in enumerate(sources):
        sentences = _candidate_sentences(text)
        sentences_by_label[label] = sentences
        for sentence in sentences:
            ranked.append((_sentence_score(question, sentence), source_rank, label, sentence))
    ranked.sort(key=lambda item: (item[0], -item[1]), reverse=True)
    chosen: list[tuple[str, str]] = []
    seen_sentences: set[str] = set()
    for score, _, label, sentence in ranked:
        if score <= 0 or sentence in seen_sentences:
            continue
        chosen.append((sentence, label))
        seen_sentences.add(sentence)
        source_sentences = sentences_by_label.get(label) or []
        if sentence in source_sentences:
            index = source_sentences.index(sentence)
            if index + 1 < len(source_sentences):
                follow = source_sentences[index + 1]
                if follow not in seen_sentences:
                    chosen.append((follow, label))
                    seen_sentences.add(follow)
        if len(chosen) >= 3:
            break
    if not chosen:
        label, text = sources[0]
        excerpt = next(iter(_candidate_sentences(text)), text[:280].strip())
        return f"{excerpt} {label}"

    return " ".join(f"{sentence} {label}" for sentence, label in chosen)


def _mock_judge(user: str) -> str:
    question = _field(user, "Question")
    answer = _field(user, "Answer")
    context = _field(user, "Context")
    faithfulness = overlap_ratio(answer, context)
    relevance = overlap_ratio(question, answer)
    if "do not have that" in answer.lower():
        relevance = min(relevance, 0.2)
        faithfulness = max(faithfulness, 0.8)
    faithfulness = round(min(1.0, max(0.0, faithfulness)), 3)
    relevance = round(min(1.0, max(0.0, relevance)), 3)
    return (
        f'{{"faithfulness": {faithfulness}, "answer_relevance": {relevance}, '
        f'"rationale": "Offline heuristic judge based on token overlap."}}'
    )


def _field(user: str, name: str) -> str:
    marker = f"{name}:"
    lines = user.splitlines()
    collecting = False
    collected: list[str] = []
    headers = {"Question:", "Answer:", "Context:"}
    for line in lines:
        if line.startswith(marker):
            collecting = True
            collected.append(line.split(":", 1)[1].strip())
            continue
        if collecting and any(line.startswith(header) for header in headers):
            break
        if collecting:
            collected.append(line)
    return "\n".join(collected).strip()
