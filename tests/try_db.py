"""Manual check: python -m tests.try_db"""
import tempfile
from pathlib import Path

from src.db import init_db, list_subjects, list_topics, save_subjects
from src.pdf_reader import extract_pdf
from src.syllabus import parse_syllabus


def main() -> None:
    subjects = parse_syllabus(extract_pdf("data/samples/syllabus.pdf").full_text)

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "test.db"
        init_db(db)
        save_subjects(subjects, "syllabus.pdf", db)
        save_subjects(subjects, "syllabus.pdf", db)  # again: must NOT duplicate

        rows = list_subjects(db_path=db)
        print(f"Subjects in DB: {len(rows)} (parsed: {len(subjects)})")
        for r in rows:
            print(f"  {r['code']:8} lab={r['is_lab']} topics={r['topic_count']}")

        ds = next(r for r in rows if r["code"] == "BCS301")
        topics = list_topics(ds["id"], db_path=db)
        print(f"\nBCS301 topics: {len(topics)}")
        print(f"First: [{topics[0]['unit']}] {topics[0]['title']}")

        assert len(rows) == len(subjects), "duplicate subjects!"
        assert len(topics) == 10, "unexpected BCS301 topic count"
        print("\nAll checks passed.")


if __name__ == "__main__":
    main()
