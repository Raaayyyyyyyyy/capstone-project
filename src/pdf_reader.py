"""PDF text extraction using PyMuPDF.

Returns text page by page so later modules (RAG, citations) can reference
page numbers.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pymupdf


@dataclass
class PageText:
    page_number: int  # 1-based, matches what a human sees in a PDF viewer
    text: str


@dataclass
class ExtractedDocument:
    name: str
    pages: list[PageText]

    @property
    def full_text(self) -> str:
        """All pages joined, skipping pages with no text."""
        return "\n\n".join(p.text for p in self.pages if p.text)

    @property
    def is_empty(self) -> bool:
        """True if no text was found (e.g. a scanned PDF with no text layer)."""
        return not self.full_text.strip()


def clean_text(text: str) -> str:
    """Normalize raw PDF text."""
    text = text.replace("\x00", "")               # null characters
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # re-join words split across lines
    text = re.sub(r"[ \t]+", " ", text)           # collapse repeated spaces/tabs
    text = re.sub(r"\n{3,}", "\n\n", text)        # collapse big blank gaps
    return text.strip()


def extract_pdf(source: str | Path | bytes, name: str | None = None) -> ExtractedDocument:
    """Extract text from a PDF given a file path or raw bytes."""
    if isinstance(source, (str, Path)):
        path = Path(source)
        if not path.exists():
            raise FileNotFoundError(f"PDF not found: {path}")
        doc = pymupdf.open(str(path))
        name = name or path.name
    elif isinstance(source, (bytes, bytearray)):
        doc = pymupdf.open(stream=bytes(source), filetype="pdf")
        name = name or "uploaded.pdf"
    else:
        raise TypeError("source must be a file path or bytes")

    pages: list[PageText] = []
    with doc:
        for index, page in enumerate(doc, start=1):
            pages.append(PageText(page_number=index, text=clean_text(page.get_text("text"))))

    return ExtractedDocument(name=name, pages=pages)
