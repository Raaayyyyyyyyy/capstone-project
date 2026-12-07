"""Semantic question -> topic matching."""
from __future__ import annotations

from dataclasses import dataclass

from src.embeddings import embed


@dataclass
class Match:
    question: str
    topic_id: int
    unit: str
    topic_title: str
    score: float  # cosine similarity, higher = closer in meaning


def topic_text(topic: dict) -> str:
    """The text we embed for a topic: heading plus its subtopics."""
    return f"{topic['title']}: {topic['subtopics']}"


def match_questions(questions: list[str], topics: list[dict]) -> list[Match]:
    """Assign every question to its single most similar topic."""
    if not questions or not topics:
        return []
    q_vecs = embed(questions)
    t_vecs = embed([topic_text(t) for t in topics])
    sims = q_vecs @ t_vecs.T  # (n_questions, n_topics)
    best = sims.argmax(axis=1)
    return [
        Match(
            question=questions[i],
            topic_id=topics[j]["id"],
            unit=topics[j]["unit"],
            topic_title=topics[j]["title"],
            score=float(sims[i, j]),
        )
        for i, j in enumerate(best)
    ]
