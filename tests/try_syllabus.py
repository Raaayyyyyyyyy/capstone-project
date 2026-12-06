"""Manual check: python -m tests.try_syllabus [pdf-path] [subject-code]"""
import sys

from src.pdf_reader import extract_pdf
from src.syllabus import parse_syllabus


def main() -> None:
    path = sys.argv[1] if len(sys.argv) > 1 else "data/samples/syllabus.pdf"
    want = sys.argv[2].upper() if len(sys.argv) > 2 else None

    subjects = parse_syllabus(extract_pdf(path).full_text)
    print(f"Found {len(subjects)} subjects\n")
    for s in subjects:
        kind = "LAB (skipped)" if s.is_lab else f"{len(s.topics)} topics"
        print(f"{s.code:8} {s.name[:50]:50} {kind}")

    if want:
        target = next((s for s in subjects if s.code == want), None)
    else:
        target = next((s for s in subjects if s.topics), None)

    if target:
        print(f"\n=== {target.code} {target.name} ===")
        for t in target.topics:
            print(f"[{t.unit:>3}] {t.title}")
            print(f"        {t.subtopics[:90]}")


if __name__ == "__main__":
    main()
