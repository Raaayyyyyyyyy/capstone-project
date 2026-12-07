"""Manual check: python -m tests.try_paper_store"""
import tempfile
from pathlib import Path

from src.db import init_db, list_subjects, list_topics, save_subjects
from src.matching import match_questions
from src.paper_store import init_paper_tables, list_papers, list_questions, save_paper
from src.papers import split_questions
from src.pdf_reader import extract_pdf
from src.syllabus import parse_syllabus


def main() -> None:
    subjects = parse_syllabus(extract_pdf("data/samples/syllabus.pdf").full_text)
    pdfs = sorted(Path("data/samples").glob("paper*.pdf"))

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "test.db"
        init_db(db)
        init_paper_tables(db)
        save_subjects(subjects, "syllabus.pdf", db)
        subj = next(s for s in list_subjects(db_path=db) if s["code"] == "BCS301")
        topics = list_topics(subj["id"], db_path=db)

        for pdf in pdfs:
            qs = split_questions(extract_pdf(pdf).full_text)
            ms = match_questions([q.text for q in qs], topics)
            save_paper(subj["id"], pdf.name, qs, ms, db)
            save_paper(subj["id"], pdf.name, qs, ms, db)  # twice: must NOT duplicate

        papers = list_papers(subj["id"], db)
        for p in papers:
            print(f"{p['name']}: {p['question_count']} questions")
        for r in list_questions(papers[0]["id"], db)[:3]:
            print(f"  {r['label']} ({r['marks']} marks) -> {r['topic']} [{r['score']:.2f}] {r['text'][:50]}")

        assert len(papers) == len(pdfs), "duplicate papers!"
        assert all(p["question_count"] == 20 for p in papers), "wrong question count"

        save_subjects(subjects, "syllabus.pdf", db)  # re-upload the syllabus
        print(f"\nPapers after re-saving the syllabus: {len(list_papers(subj['id'], db))}")
        print("(0 is expected: re-saving a subject cascades and deletes its papers)")
        print("\nAll checks passed.")


if __name__ == "__main__":
    main()
