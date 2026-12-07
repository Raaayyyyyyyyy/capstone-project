"""Manual check: python -m tests.try_scoring"""
import tempfile
from pathlib import Path

from src.db import init_db, list_subjects, list_topics, save_subjects
from src.matching import match_questions
from src.paper_store import init_paper_tables, save_paper
from src.papers import split_questions
from src.pdf_reader import extract_pdf
from src.scoring import score_topics
from src.syllabus import parse_syllabus


def main() -> None:
    pdfs = sorted(Path("data/samples").glob("paper*.pdf"))
    if not pdfs:
        print("No paper*.pdf found. Run: python -m tests.make_sample_papers")
        return
    subjects = parse_syllabus(extract_pdf("data/samples/syllabus.pdf").full_text)

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "test.db"
        init_db(db)
        init_paper_tables(db)
        save_subjects(subjects, "syllabus.pdf", db)
        subj = next(s for s in list_subjects(db_path=db) if s["code"] == "BCS301")
        topics = list_topics(subj["id"], db_path=db)

        total = 0
        for pdf in pdfs:
            qs = split_questions(extract_pdf(pdf).full_text)
            total += len(qs)
            save_paper(subj["id"], pdf.name, qs, match_questions([q.text for q in qs], topics), db)

        df, n_papers = score_topics(subj["id"], db)
        print(f"{n_papers} papers, {total} questions\n")
        print(df[["unit", "title", "questions", "marks", "papers", "importance", "priority"]]
              .to_string(index=False))

        assert df["questions"].sum() == total, "question counts don't add up"
        assert df["importance"].between(0, 100).all(), "importance out of range"
        assert df["importance"].iloc[0] == df["importance"].max(), "not sorted"
        print("\nAll checks passed.")


if __name__ == "__main__":
    main()
