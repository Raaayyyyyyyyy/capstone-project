"""Manual check: python -m tests.try_papers"""
from collections import Counter
from pathlib import Path

from src.db import list_subjects, list_topics
from src.matching import match_questions
from src.papers import split_questions
from src.pdf_reader import extract_pdf


def main() -> None:
    pdfs = sorted(Path("data/samples").glob("paper*.pdf"))
    if not pdfs:
        print("No paper*.pdf in data/samples. Run: python -m tests.make_sample_papers")
        return

    all_q = []
    for pdf in pdfs:
        qs = split_questions(extract_pdf(pdf).full_text)
        print(f"{pdf.name}: {len(qs)} questions")
        for q in qs[:2] + qs[-1:]:
            print(f"   {q.label:>3} ({q.marks} marks) {q.text[:70]}")
        all_q += qs

    subject = next((s for s in list_subjects() if s["code"] == "BCS301"), None)
    if subject is None:
        print("BCS301 not in the database. Upload the syllabus on the Syllabus page first.")
        return
    topics = list_topics(subject["id"])
    matches = match_questions([q.text for q in all_q], topics)

    counts = Counter(m.topic_title for m in matches)
    print(f"\nQuestions per topic ({len(all_q)} total):")
    for t in topics:
        print(f"  {t['title']:18} {counts.get(t['title'], 0)}")

    print("\n5 least confident matches:")
    for m in sorted(matches, key=lambda m: m.score)[:5]:
        print(f"  score={m.score:.2f} -> {m.topic_title:16} | {m.question[:60]}")


if __name__ == "__main__":
    main()
