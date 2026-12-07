"""Split note text into chunks small enough to embed and search."""
from __future__ import annotations

import re
from dataclasses import dataclass

from src.pdf_reader import PageText


@dataclass
class Chunk:
    page: int
    text: str


def _sentences(paragraph: str) -> list[str]:
    paragraph = re.sub(r"\s*\n\s*", " ", paragraph)  # undo PDF line wraps
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", paragraph) if s.strip()]


def chunk_pages(pages: list[PageText], max_chars: int = 600, min_chars: int = 40) -> list[Chunk]:
    """Greedily pack sentences into chunks of at most ~max_chars, page by page."""
    chunks: list[Chunk] = []
    for page in pages:
        buf = ""
        for paragraph in re.split(r"\n\s*\n", page.text):
            for sentence in _sentences(paragraph):
                if buf and len(buf) + 1 + len(sentence) > max_chars:
                    chunks.append(Chunk(page.page_number, buf))
                    buf = ""
                buf = f"{buf} {sentence}".strip()
        if buf:
            chunks.append(Chunk(page.page_number, buf))
    return [c for c in chunks if len(c.text) >= min_chars]
