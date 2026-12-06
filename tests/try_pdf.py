"""Manual check: python -m tests.try_pdf <path-to-pdf>"""
import sys

from src.pdf_reader import extract_pdf


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python -m tests.try_pdf <path-to-pdf>")
        return

    doc = extract_pdf(sys.argv[1])
    print(f"File: {doc.name}")
    print(f"Pages: {len(doc.pages)}")

    for page in doc.pages[:5]:
        print(f"  page {page.page_number}: {len(page.text)} characters")

    if doc.is_empty:
        print("\nWARNING: no text found. This may be a scanned PDF (images only).")
        return

    first = next(p for p in doc.pages if p.text)
    print(f"\n--- first 500 characters of page {first.page_number} ---")
    print(first.text[:500])


if __name__ == "__main__":
    main()
