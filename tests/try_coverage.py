"""Manual check: python -m tests.try_coverage"""
from pathlib import Path

from src.chunking import chunk_pages
from src.coverage import COVERED, PARTIAL, coverage_report
from src.pdf_reader import extract_pdf
from src.syllabus import parse_syllabus


def main() -> None:
    notes_path = Path("data/samples/notes_sample.pdf")
    if not notes_path.exists():
        print("Run first: python -m tests.make_sample_notes")
        return

    subjects = parse_syllabus(extract_pdf("data/samples/syllabus.pdf").full_text)
    ds = next(s for s in subjects if s.code == "BCS301")
    topics = [{"id": i, "unit": t.unit, "title": t.title, "subtopics": t.subtopics}
              for i, t in enumerate(ds.topics)]

    notes = extract_pdf(notes_path)
    chunks = chunk_pages(notes.pages)
    print(f"Notes: {len(notes.pages)} pages -> {len(chunks)} chunks")
    print(f"Thresholds: Covered >= {COVERED}, Partial >= {PARTIAL}\n")

    report = coverage_report(topics, chunks)
    for r in report:
        page = f"p{r.page}" if r.page else "-"
        print(f"{r.status:8} {r.score:.2f} {page:>3}  [{r.unit:>3}] {r.title}")

    counts = {s: sum(r.status == s for r in report) for s in ("Covered", "Partial", "Missing")}
    print(f"\n{counts}")


if __name__ == "__main__":
    main()
