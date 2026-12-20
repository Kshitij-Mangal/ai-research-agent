"""Markdown-aware text chunking for the RAG pipeline.

Strategy
--------
1. Split the report into sections at Markdown headings (``#`` .. ``######``).
   Headings inside fenced code blocks are ignored.
2. Pack small adjacent sections together until ``chunk_size`` words is reached,
   so we don't create dozens of tiny chunks.
3. Split sections longer than ``chunk_size`` using a sliding window with
   ``overlap`` words, so facts near a boundary appear in both chunks.

Overlap is only applied inside a long section. A heading is already a natural
boundary between topics, so overlapping across sections would add duplicate
text without improving retrieval.

This module is pure Python: no database, network or API access.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

DEFAULT_CHUNK_SIZE_WORDS = 500
DEFAULT_OVERLAP_WORDS = 50

_HEADING_RE = re.compile(r"^#{1,6}\s+(.+?)\s*$")
_FENCE_RE = re.compile(r"^\s*(```|~~~)")
# A "word" plus its trailing whitespace. Keeping the whitespace means joined
# tokens reproduce the original text, including newlines in Markdown tables.
_TOKEN_RE = re.compile(r"\S+\s*")


@dataclass(frozen=True, slots=True)
class Chunk:
    """A piece of a document ready to be embedded."""

    index: int
    text: str
    heading: str | None
    word_count: int


@dataclass(frozen=True, slots=True)
class _Section:
    heading: str | None
    text: str


def chunk_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE_WORDS,
    overlap: int = DEFAULT_OVERLAP_WORDS,
) -> list[Chunk]:
    """Split ``text`` into ordered chunks of at most ``chunk_size`` words.

    Args:
        text: Markdown or plain text, e.g. a generated research report.
        chunk_size: Maximum words per chunk.
        overlap: Words shared by consecutive chunks of one long section.

    Returns:
        Chunks in document order. Empty or whitespace-only input gives ``[]``.

    Raises:
        ValueError: If ``chunk_size`` or ``overlap`` are invalid.
    """
    _validate_params(chunk_size, overlap)

    if not text or not text.strip():
        return []

    pieces: list[tuple[str | None, str]] = []
    buffer_heading: str | None = None
    buffer_parts: list[str] = []
    buffer_words = 0

    def flush_buffer() -> None:
        nonlocal buffer_heading, buffer_parts, buffer_words
        if buffer_parts:
            pieces.append((buffer_heading, "\n\n".join(buffer_parts)))
        buffer_heading, buffer_parts, buffer_words = None, [], 0

    for section in _split_sections(text):
        section_words = _count_words(section.text)

        if section_words > chunk_size:
            flush_buffer()
            for window in _sliding_windows(section.text, chunk_size, overlap):
                pieces.append((section.heading, window))
            continue

        if buffer_words + section_words > chunk_size:
            flush_buffer()

        if not buffer_parts:
            buffer_heading = section.heading
        buffer_parts.append(section.text)
        buffer_words += section_words

    flush_buffer()

    return [
        Chunk(
            index=index,
            text=piece_text,
            heading=heading,
            word_count=_count_words(piece_text),
        )
        for index, (heading, piece_text) in enumerate(pieces)
    ]


def _validate_params(chunk_size: int, overlap: int) -> None:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than 0")
    if overlap < 0:
        raise ValueError("overlap cannot be negative")
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")


def _count_words(text: str) -> int:
    return len(_TOKEN_RE.findall(text))


def _split_sections(text: str) -> list[_Section]:
    """Split Markdown into sections, each starting at a heading line."""
    sections: list[_Section] = []
    heading: str | None = None
    lines: list[str] = []
    in_code_block = False

    def flush() -> None:
        body = "\n".join(lines).strip()
        if body:
            sections.append(_Section(heading=heading, text=body))

    for line in text.splitlines():
        if _FENCE_RE.match(line):
            in_code_block = not in_code_block

        match = None if in_code_block else _HEADING_RE.match(line)
        if match:
            flush()
            heading = match.group(1)
            lines = [line]
        else:
            lines.append(line)

    flush()
    return sections


def _sliding_windows(text: str, size: int, overlap: int) -> list[str]:
    """Cut ``text`` into windows of ``size`` words sharing ``overlap`` words."""
    tokens = _TOKEN_RE.findall(text)
    windows: list[str] = []
    start = 0

    while start < len(tokens):
        end = min(start + size, len(tokens))
        windows.append("".join(tokens[start:end]).strip())
        if end == len(tokens):
            break
        start = end - overlap

    return windows
