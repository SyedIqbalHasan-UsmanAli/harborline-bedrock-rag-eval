"""Split markdown documents into overlapping, heading-aware chunks."""

from __future__ import annotations

import re
from pathlib import Path

from harbor_rag.models import Chunk

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$", re.MULTILINE)


def _split_sections(text: str) -> list[tuple[str, str]]:
    matches = list(HEADING_RE.finditer(text))
    if not matches:
        return [("", text.strip())]

    sections: list[tuple[str, str]] = []
    if matches[0].start() > 0:
        preamble = text[: matches[0].start()].strip()
        if preamble:
            sections.append(("", preamble))

    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        heading = match.group(2).strip()
        body = text[start:end].strip()
        section_text = f"{heading}\n{body}".strip() if body else heading
        sections.append((heading, section_text))
    return sections


def _window_text(text: str, max_chars: int, overlap_chars: int) -> list[tuple[int, int, str]]:
    if len(text) <= max_chars:
        return [(0, len(text), text)]

    windows: list[tuple[int, int, str]] = []
    start = 0
    while start < len(text):
        end = min(len(text), start + max_chars)
        if end < len(text):
            split_at = text.rfind("\n", start + max_chars // 2, end)
            if split_at == -1:
                split_at = text.rfind(" ", start + max_chars // 2, end)
            if split_at != -1:
                end = split_at
        piece = text[start:end].strip()
        if piece:
            windows.append((start, end, piece))
        if end >= len(text):
            break
        start = max(end - overlap_chars, start + 1)
    return windows


def chunk_markdown(
    text: str,
    *,
    doc_id: str,
    source_path: str,
    title: str | None = None,
    max_chars: int = 900,
    overlap_chars: int = 140,
) -> list[Chunk]:
    doc_title = title or Path(doc_id).stem.replace("-", " ")
    chunks: list[Chunk] = []
    cursor = 0
    for heading, section in _split_sections(text):
        section_start = text.find(section, cursor)
        if section_start == -1:
            section_start = cursor
        for offset, (rel_start, rel_end, piece) in enumerate(
            _window_text(section, max_chars=max_chars, overlap_chars=overlap_chars)
        ):
            chunk_id = f"{doc_id}::{len(chunks):03d}"
            chunks.append(
                Chunk(
                    chunk_id=chunk_id,
                    doc_id=doc_id,
                    title=doc_title,
                    heading=heading or doc_title,
                    text=piece,
                    source_path=source_path,
                    start_char=section_start + rel_start,
                    end_char=section_start + rel_end,
                    metadata={"window": offset},
                )
            )
        cursor = section_start + len(section)
    return chunks


def load_corpus(corpus_dir: Path, max_chars: int, overlap_chars: int) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(corpus_dir.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        title_match = HEADING_RE.search(text)
        title = title_match.group(2).strip() if title_match else path.stem
        chunks.extend(
            chunk_markdown(
                text,
                doc_id=path.name,
                source_path=str(path),
                title=title,
                max_chars=max_chars,
                overlap_chars=overlap_chars,
            )
        )
    return chunks
