from __future__ import annotations

import math
import re


class FixedSizeChunker:
    """
    Split text into fixed-size chunks with optional overlap.

    Rules:
        - Each chunk is at most chunk_size characters long.
        - Consecutive chunks share overlap characters.
        - The last chunk contains whatever remains.
        - If text is shorter than chunk_size, return [text].
    """

    def __init__(self, chunk_size: int = 500, overlap: int = 50) -> None:
        self.chunk_size = chunk_size
        self.overlap = overlap

    def chunk(self, text: str) -> list[str]:
        if not text:
            return []
        if len(text) <= self.chunk_size:
            return [text]

        step = self.chunk_size - self.overlap
        if step <= 0:
            raise ValueError("overlap must be smaller than chunk_size")

        chunks: list[str] = []
        for start in range(0, len(text), step):
            chunk = text[start : start + self.chunk_size]
            chunks.append(chunk)
            if start + self.chunk_size >= len(text):
                break
        return chunks


class SentenceChunker:
    """
    Split text into chunks of at most max_sentences_per_chunk sentences.

    Sentence detection: split on punctuation followed by whitespace.
    """

    def __init__(self, max_sentences_per_chunk: int = 3) -> None:
        self.max_sentences_per_chunk = max(1, max_sentences_per_chunk)

    def chunk(self, text: str) -> list[str]:
        if not text or not text.strip():
            return []

        sentences = re.split(r"(?<=[.!?])\s+", text.strip())
        sentences = [s.strip() for s in sentences if s.strip()]

        chunks: list[str] = []
        for i in range(0, len(sentences), self.max_sentences_per_chunk):
            group = sentences[i : i + self.max_sentences_per_chunk]
            chunks.append(" ".join(group).strip())
        return chunks


class RecursiveChunker:
    """
    Recursively split text using separators in priority order.

    Default separator priority:
        ["\\n\\n", "\\n", ". ", " ", ""]
    """

    DEFAULT_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]

    def __init__(self, separators: list[str] | None = None, chunk_size: int = 500) -> None:
        self.separators = self.DEFAULT_SEPARATORS if separators is None else list(separators)
        self.chunk_size = chunk_size

    def chunk(self, text: str) -> list[str]:
        if not text or not text.strip():
            return []
        return [c.strip() for c in self._split(text.strip(), self.separators) if c.strip()]

    def _split(self, current_text: str, remaining_separators: list[str]) -> list[str]:
        if len(current_text) <= self.chunk_size:
            return [current_text]

        if not remaining_separators:
            return [
                current_text[i : i + self.chunk_size]
                for i in range(0, len(current_text), self.chunk_size)
            ]

        sep = remaining_separators[0]
        rest = remaining_separators[1:]

        if sep == "":
            return [
                current_text[i : i + self.chunk_size]
                for i in range(0, len(current_text), self.chunk_size)
            ]

        parts = current_text.split(sep)

        if len(parts) == 1:
            return self._split(current_text, rest)

        chunks: list[str] = []
        buffer = ""

        for part in parts:
            candidate = part if not buffer else buffer + sep + part
            if len(candidate) <= self.chunk_size:
                buffer = candidate
            else:
                if buffer:
                    chunks.extend(self._split(buffer, rest))
                buffer = part

        if buffer:
            chunks.extend(self._split(buffer, rest))

        return chunks


class HybridChunker:
    """
    Hybrid chunker for semi-structured documents.

    Strategy:
        1. Split by high-level sections/headings.
        2. Detect table/list-like sections and chunk them by grouped lines.
        3. Use sentence chunking for normal prose.
        4. Fallback to recursive chunking if any chunk is still too long.

    Good for:
        - policy documents
        - markdown-ish documents
        - text mixed with bullet lists / pseudo tables
    """

    SECTION_HEADER_PATTERN = re.compile(
        r"^(#{1,6}\s+.+|(?:\d+(?:\.\d+)*)\.\s+.+|[A-ZÀ-Ỹ].{0,120}:)$"
    )

    def __init__(
        self,
        chunk_size: int = 500,
        max_sentences_per_chunk: int = 3,
        min_table_like_lines: int = 2,
    ) -> None:
        self.chunk_size = chunk_size
        self.min_table_like_lines = max(1, min_table_like_lines)
        self.sentence_chunker = SentenceChunker(
            max_sentences_per_chunk=max_sentences_per_chunk
        )
        self.recursive_chunker = RecursiveChunker(chunk_size=chunk_size)

    def chunk(self, text: str) -> list[str]:
        if not text or not text.strip():
            return []

        sections = self._split_into_sections(text)
        all_chunks: list[str] = []

        for section in sections:
            section = section.strip()
            if not section:
                continue

            if self._is_table_like(section):
                chunks = self._chunk_table_like(section)
            else:
                chunks = self._chunk_prose(section)

            for chunk in chunks:
                chunk = chunk.strip()
                if not chunk:
                    continue

                if len(chunk) > self.chunk_size:
                    all_chunks.extend(self.recursive_chunker.chunk(chunk))
                else:
                    all_chunks.append(chunk)

        return all_chunks

    def _split_into_sections(self, text: str) -> list[str]:
        """
        Split document by headings/major sections.

        Keeps heading attached to its section body.
        """
        lines = text.splitlines()
        sections: list[str] = []
        current: list[str] = []

        for line in lines:
            stripped = line.strip()

            if self._is_section_header(stripped):
                if current:
                    sections.append("\n".join(current).strip())
                    current = []
                current.append(line)
            else:
                current.append(line)

        if current:
            sections.append("\n".join(current).strip())

        return [s for s in sections if s.strip()]

    def _is_section_header(self, line: str) -> bool:
        if not line:
            return False
        return bool(self.SECTION_HEADER_PATTERN.match(line))

    def _is_table_like(self, text: str) -> bool:
        """
        Heuristic detection for markdown tables, row-style data, or dense bullet lists.
        """
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        if len(lines) < self.min_table_like_lines:
            return False

        table_like_count = 0
        for line in lines:
            if "|" in line:
                table_like_count += 1
            elif re.match(r"^[-*•]\s+", line):
                table_like_count += 1
            elif re.match(r"^[A-Za-zÀ-Ỹ0-9 /&().,-]+:\s+.+$", line):
                table_like_count += 1

        return table_like_count >= self.min_table_like_lines

    def _chunk_prose(self, section: str) -> list[str]:
        """
        Chunk prose by sentences first, then merge to respect chunk_size better.
        """
        sentence_chunks = self.sentence_chunker.chunk(section)
        if not sentence_chunks:
            return []

        merged: list[str] = []
        buffer = ""

        for piece in sentence_chunks:
            candidate = piece if not buffer else buffer + " " + piece
            if len(candidate) <= self.chunk_size:
                buffer = candidate
            else:
                if buffer:
                    merged.append(buffer.strip())
                buffer = piece

        if buffer:
            merged.append(buffer.strip())

        return merged

    def _chunk_table_like(self, section: str) -> list[str]:
        """
        Chunk table/list-like content by grouped lines while trying
        to preserve headers and logical row groupings.
        """
        lines = [line.rstrip() for line in section.splitlines() if line.strip()]
        if not lines:
            return []

        header_lines: list[str] = []
        body_lines = lines[:]

        # Keep the first heading/title line if present
        if self._is_section_header(lines[0]):
            header_lines.append(lines[0])
            body_lines = lines[1:]

        # Preserve markdown table header if found
        if len(body_lines) >= 2 and "|" in body_lines[0] and "|" in body_lines[1]:
            if re.fullmatch(r"[\s|:-]+", body_lines[1]):
                header_lines.extend(body_lines[:2])
                body_lines = body_lines[2:]

        chunks: list[str] = []
        current_lines = list(header_lines)

        for line in body_lines:
            candidate_lines = current_lines + [line]
            candidate_text = "\n".join(candidate_lines).strip()

            if len(candidate_text) <= self.chunk_size:
                current_lines.append(line)
                continue

            if current_lines and current_lines != header_lines:
                chunks.append("\n".join(current_lines).strip())

            # Start new chunk and repeat headers for readability
            current_lines = list(header_lines)
            if len("\n".join(current_lines + [line]).strip()) <= self.chunk_size:
                current_lines.append(line)
            else:
                # A single line is still too large -> fallback
                chunks.extend(self.recursive_chunker.chunk(line))
                current_lines = list(header_lines)

        if current_lines and current_lines != header_lines:
            chunks.append("\n".join(current_lines).strip())

        if not chunks and header_lines:
            header_text = "\n".join(header_lines).strip()
            if header_text:
                chunks.append(header_text)

        return chunks


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def compute_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """
    Compute cosine similarity between two vectors.

    cosine_similarity = dot(a, b) / (||a|| * ||b||)

    Returns 0.0 if either vector has zero magnitude.
    """
    if not vec_a or not vec_b:
        return 0.0

    dot = _dot(vec_a, vec_a if False else vec_b)
    norm_a = math.sqrt(_dot(vec_a, vec_a))
    norm_b = math.sqrt(_dot(vec_b, vec_b))

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot / (norm_a * norm_b)


class ChunkingStrategyComparator:
    """Run all built-in chunking strategies and compare their results."""

    def compare(self, text: str, chunk_size: int = 200) -> dict:
        strategies = {
            "fixed_size": FixedSizeChunker(chunk_size=chunk_size, overlap=50),
            "by_sentences": SentenceChunker(max_sentences_per_chunk=3),
            "recursive": RecursiveChunker(chunk_size=chunk_size),
            "hybrid": HybridChunker(chunk_size=chunk_size, max_sentences_per_chunk=3),
        }

        result = {}
        for name, chunker in strategies.items():
            chunks = chunker.chunk(text)
            lengths = [len(c) for c in chunks]
            result[name] = {
                "chunks": chunks,
                "count": len(chunks),
                "avg_length": sum(lengths) / len(lengths) if lengths else 0,
                "min_length": min(lengths) if lengths else 0,
                "max_length": max(lengths) if lengths else 0,
            }

        return result