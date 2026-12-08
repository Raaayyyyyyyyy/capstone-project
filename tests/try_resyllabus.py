"""Manual check: python -m tests.try_resyllabus  (no sample files or model needed)"""
import tempfile
from pathlib import Path

import numpy as np

from src.chunking import Chunk
from src.db import init_db, list_subjects, list_topics, save_subjects
from src.matching import Match
from src.note_store import init_note_tables, list_notes, save_notes
from src.paper_store import init_paper_tables, list_papers, list_questions, save_paper
from src.papers import Question
from src.syllabus import Subject, Topic


def main() -> None:
    first = [Subject("BCS301", "Data Structure",
                     topics=[Topic("I", "Arrays", "a"), Topic("II", "Stacks", "s")])]
    second = [Subject("BCS301", "Data Structures",
                      topics=[Topic("I", "Arrays", "changed"), Topic("III", "Trees", "t")])]

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "test.db"
        init_db(db)
        init_paper_tables(db)
        init_note_tables(db)
        save_subjects(first, "a.pdf", db)
        sid = list_subjects(db)[0]["id"]
        arrays, stacks = list_topics(sid, db)
        save_paper(sid, "p.pdf", [Question("a", "q1", 2), Question("b", "q2", 2)],
                   [Match("q1", arrays["id"], "I", "Arrays", .9),
                    Match("q2", stacks["id"], "II", "Stacks", .9)], db)
        save_notes(sid, "n.pdf", [Chunk(1, "note")], np.zeros((1, 384)), db)

        save_subjects(second, "b.pdf", db)
        subject = list_subjects(db)[0]
        topics = list_topics(sid, db)
        assert subject["id"] == sid and subject["name"] == "Data Structures"
        assert len(list_papers(sid, db)) == 1 and len(list_notes(sid, db)) == 1, "data lost!"
        assert [t["title"] for t in topics] == ["Arrays", "Trees"]
        assert topics[0]["id"] == arrays["id"] and topics[0]["subtopics"] == "changed"
        paper = list_papers(sid, db)[0]["id"]
        assert [q["topic"] for q in list_questions(paper, db)] == ["Arrays", None]
    print("All checks passed.")


if __name__ == "__main__":
    main()
