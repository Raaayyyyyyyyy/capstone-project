"""Notes coverage: which syllabus topics do the student's notes actually cover?"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from src.chunking import Chunk
from src.embeddings import embed
from src.matching import topic_text

# Calibrated on sample data: unrelated same-domain text scores up to ~0.40,
# well-covered topics ~0.70+. Real notes score lower, so the UI has sliders.
COVERED = 0.60
PARTIAL = 0.45


@dataclass
class TopicCoverage:
    topic_id: int
    unit: str
    title: str
    score: float          # best cosine similarity to any chunk of notes
    status: str           # "Covered" | "Partial" | "Missing"
    page: int | None      # page of the best chunk (None when Missing)
    evidence: str         # text of that chunk ("" when Missing)
    source: str = ""      # which notes file it came from


def status_for(score: float, covered: float = COVERED, partial: float = PARTIAL) -> str:
    if score >= covered:
        return "Covered"
    if score >= partial:
        return "Partial"
    return "Missing"


def coverage_from_vectors(topics: list[dict], chunks: list[Chunk], chunk_vecs: np.ndarray | None,
                          covered: float = COVERED, partial: float = PARTIAL) -> list[TopicCoverage]:
    """Classify every topic using already-computed chunk embeddings."""
    if not topics:
        return []
    if not chunks or chunk_vecs is None:
        return [TopicCoverage(t.get("id", 0), t["unit"], t["title"], 0.0, "Missing", None, "")
                for t in topics]

    sims = embed([topic_text(t) for t in topics]) @ chunk_vecs.T
    best = sims.argmax(axis=1)
    report = []
    for i, t in enumerate(topics):
        j = int(best[i])
        score = float(sims[i, j])
        status = status_for(score, covered, partial)
        found = status != "Missing"
        report.append(TopicCoverage(
            t.get("id", 0), t["unit"], t["title"], score, status,
            chunks[j].page if found else None,
            chunks[j].text if found else "",
            getattr(chunks[j], "source", "") if found else "",
        ))
    return report


def coverage_report(topics: list[dict], chunks: list[Chunk],
                    covered: float = COVERED, partial: float = PARTIAL) -> list[TopicCoverage]:
    """Embed the chunks, then classify every topic."""
    vecs = embed([c.text for c in chunks]) if chunks else None
    return coverage_from_vectors(topics, chunks, vecs, covered, partial)
