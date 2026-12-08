"""Print real similarity scores for your saved notes, to check rag.MIN_SCORE.

Run: python -m tests.try_rag_scores "your question" "an unrelated question"
"""
import sys

from src.db import list_subjects
from src.note_store import load_chunks
from src.rag import MIN_SCORE, retrieve


def main() -> None:
    questions = sys.argv[1:] or ["What is a stack?", "Who won the cricket world cup?"]
    for s in list_subjects():
        chunks, vecs = load_chunks(s["id"])
        if not chunks:
            continue
        for q in questions:
            hits = retrieve(q, chunks, vecs, min_score=-1.0)
            scores = " ".join(f"{h.score:.2f}" for h in hits)
            print(f"{s['code']} (cutoff {MIN_SCORE}) {q!r}: {scores}")


if __name__ == "__main__":
    main()
