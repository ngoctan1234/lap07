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

    Sentence detection: split on ". ", "! ", "? " or ".\n".
    Strip extra whitespace from each chunk.
    """

    def __init__(self, max_sentences_per_chunk: int = 3) -> None:
        self.max_sentences_per_chunk = max(1, max_sentences_per_chunk)

    def chunk(self, text: str) -> list[str]:
        # TODO: split into sentences, group into chunks
        if not text or not text.strip():
            return []

        sentences = re.split(r'(?<=[.!?])\s+', text.strip())
        sentences = [s.strip() for s in sentences if s.strip()]

        chunks = []
        for i in range(0, len(sentences), self.max_sentences_per_chunk):
            group = sentences[i:i + self.max_sentences_per_chunk]
            chunks.append(" ".join(group).strip())
        return chunks


class RecursiveChunker:
    """
    Recursively split text using separators in priority order.

    Default separator priority:
        ["\n\n", "\n", ". ", " ", ""]
    """

    DEFAULT_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]

    def __init__(self, separators: list[str] | None = None, chunk_size: int = 500) -> None:
        self.separators = self.DEFAULT_SEPARATORS if separators is None else list(separators)
        self.chunk_size = chunk_size

    def chunk(self, text: str) -> list[str]:
        """Split text recursively by separators."""
        if not text or not text.strip():
            return []
        return [c.strip() for c in self._split(text.strip(), self.separators) if c.strip()]

    def _split(self, current_text: str, remaining_separators: list[str]) -> list[str]:
        """Recursive helper: try separator, recurse if needed."""
        # Base case: text is small enough
        if len(current_text) <= self.chunk_size:
            return [current_text]

        # If no separators left, split by fixed size
        if not remaining_separators:
            return [current_text[i:i+self.chunk_size] for i in range(0, len(current_text), self.chunk_size)]

        sep = remaining_separators[0]
        rest = remaining_separators[1:]

        # Empty separator means fixed-size fallback
        if sep == "":
            return [current_text[i:i+self.chunk_size] for i in range(0, len(current_text), self.chunk_size)]

        parts = current_text.split(sep)

        # If split is ineffective, try next separator
        if len(parts) == 1:
            return self._split(current_text, rest)

        chunks = []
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


class SectionChunker:
    """
    Chunk by Markdown headers (sections).
    
    Strategy: 
    - Mỗi section (## Header) = 1 chunk
    - Giữ nguyên cấu trúc (header + nội dung)
    - Nếu section quá lớn (> chunk_size), split thêm
    
    Phù hợp cho: Policy, SOP, docs kỹ thuật, FAQ
    """
    
    def __init__(self, chunk_size: int = 1000) -> None:
        self.chunk_size = chunk_size
    
    def chunk(self, text: str) -> list[str]:
        """Split by ## Sections, keep header in each chunk."""
        if not text:
            return []
        
        lines = text.split('\n')
        chunks = []
        current_chunk = []
        
        for line in lines:
            # Nếu gặp ## Header mới + current_chunk không rỗng
            if line.startswith('## ') and current_chunk:
                # Lưu chunk hiện tại
                chunk_text = '\n'.join(current_chunk).strip()
                if chunk_text:
                    chunks.append(chunk_text)
                current_chunk = [line]
            else:
                current_chunk.append(line)
        
        # Chunk cuối cùng
        if current_chunk:
            chunk_text = '\n'.join(current_chunk).strip()
            if chunk_text:
                chunks.append(chunk_text)
        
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



class ContextAwareSectionChunker:
    """
    Custom chunker optimized for Vietnamese policy/sales markdown documents.

    Strategy:
        1. Split by markdown headers (##, ###) into sections.
        2. Prepend document title (# header) and parent section header
           to every chunk so each chunk is self-contained.
        3. Keep markdown tables intact within a chunk when possible.
        4. If a section exceeds chunk_size, split at paragraph or
           table-row boundaries (never mid-row).
        5. Merge tiny adjacent sections that fit within chunk_size.

    Why this works better for VinFast policy docs:
        - Tables contain critical data (prices, dates, conditions).
        - Headers provide essential context for retrieval matching.
        - Keeping header + table together improves semantic relevance.
    """

    def __init__(self, chunk_size: int = 800, overlap_header: bool = True) -> None:
        self.chunk_size = chunk_size
        self.overlap_header = overlap_header

    def chunk(self, text: str) -> list[str]:
        if not text or not text.strip():
            return []

        lines = text.strip().split('\n')

        # Extract document title (first # line)
        doc_title = ""
        for line in lines:
            if line.startswith('# ') and not line.startswith('## '):
                doc_title = line.strip()
                break

        # Parse into sections: list of (header_chain, body_lines)
        sections = self._parse_sections(lines, doc_title)

        # Build chunks: merge small sections, split large ones
        chunks: list[str] = []
        buffer = ""

        for header_prefix, body in sections:
            section_text = (header_prefix + "\n" + body).strip() if header_prefix else body.strip()

            if not section_text:
                continue

            # Try merging with buffer
            if buffer:
                candidate = buffer + "\n\n" + section_text
                if len(candidate) <= self.chunk_size:
                    buffer = candidate
                    continue
                else:
                    chunks.append(buffer.strip())
                    buffer = ""

            # Section fits in one chunk
            if len(section_text) <= self.chunk_size:
                buffer = section_text
                continue

            # Section too large -> split preserving table rows
            sub_chunks = self._split_large_section(header_prefix, body)
            chunks.extend(sub_chunks)

        if buffer:
            chunks.append(buffer.strip())

        return [c for c in chunks if c.strip()]

    def _parse_sections(self, lines: list[str], doc_title: str) -> list[tuple[str, str]]:
        """Parse lines into (header_prefix, body) tuples."""
        sections: list[tuple[str, str]] = []
        current_h2 = ""
        current_header = ""
        body_lines: list[str] = []
        header_prefix = ""

        def _build_prefix(h2: str, h3: str, title: str) -> str:
            parts = []
            if self.overlap_header and title:
                parts.append(title)
            if h2:
                parts.append(h2)
            if h3 and h3 != h2:
                parts.append(h3)
            return "\n".join(parts)

        for line in lines:
            stripped = line.strip()

            if stripped.startswith('## '):
                # Save previous section
                if body_lines or current_header:
                    sections.append((header_prefix, "\n".join(body_lines)))
                    body_lines = []

                current_h2 = stripped
                current_header = stripped
                header_prefix = _build_prefix(current_h2, "", doc_title)

            elif stripped.startswith('### ') or stripped.startswith('#### '):
                # Save previous section
                if body_lines or current_header:
                    sections.append((header_prefix, "\n".join(body_lines)))
                    body_lines = []

                current_header = stripped
                header_prefix = _build_prefix(current_h2, stripped, doc_title)

            elif stripped.startswith('# ') and not stripped.startswith('## '):
                # Document title line - skip as content, already captured
                continue
            else:
                body_lines.append(line)

        # Last section
        if body_lines:
            sections.append((header_prefix, "\n".join(body_lines)))

        # Merge preamble (no header) into the first headed section
        cleaned = [(h, b) for h, b in sections if b.strip()]
        if len(cleaned) >= 2 and not cleaned[0][0]:
            preamble_body = cleaned[0][1]
            next_header, next_body = cleaned[1]
            merged_body = preamble_body.strip() + "\n\n" + next_body
            cleaned = [(next_header, merged_body)] + cleaned[2:]
        return cleaned

    def _split_large_section(self, header_prefix: str, body: str) -> list[str]:
        """Split an oversized section at paragraph or table-row boundaries."""
        lines = body.split('\n')
        chunks: list[str] = []
        current_lines: list[str] = []

        prefix_len = len(header_prefix) + 1 if header_prefix else 0
        budget = self.chunk_size - prefix_len

        for line in lines:
            candidate = "\n".join(current_lines + [line])
            if len(candidate) <= budget:
                current_lines.append(line)
            else:
                if current_lines:
                    chunk_body = "\n".join(current_lines).strip()
                    if chunk_body:
                        full = (header_prefix + "\n" + chunk_body).strip() if header_prefix else chunk_body
                        chunks.append(full)
                current_lines = [line]

        if current_lines:
            chunk_body = "\n".join(current_lines).strip()
            if chunk_body:
                full = (header_prefix + "\n" + chunk_body).strip() if header_prefix else chunk_body
                chunks.append(full)

        return chunks


def _dot(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def compute_similarity(vec_a: list[float], vec_b: list[float]) -> float:
    """
    Compute cosine similarity between two vectors.

    cosine_similarity = dot(a, b) / (||a|| * ||b||)

    Returns 0.0 if either vector has zero magnitude.
    """
    # TODO: implement cosine similarity formula
    if not vec_a or not vec_b:
        return 0.0

    dot = _dot(vec_a, vec_b)
    norm_a = math.sqrt(_dot(vec_a, vec_a))
    norm_b = math.sqrt(_dot(vec_b, vec_b))

    if norm_a == 0 or norm_b == 0:
        return 0.0

    return dot / (norm_a * norm_b)


class ChunkingStrategyComparator:
    """Run all built-in chunking strategies and compare their results."""

    def compare(self, text: str, chunk_size: int = 200) -> dict:
        # TODO: call each chunker, compute stats, return comparison dict
        strategies = {
            "fixed_size": FixedSizeChunker(chunk_size=chunk_size, overlap=50),
            "by_sentences": SentenceChunker(max_sentences_per_chunk=3),
            "recursive": RecursiveChunker(chunk_size=chunk_size),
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
