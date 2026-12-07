"""Manual check: python -m tests.try_note_store"""
import tempfile
from pathlib import Path

import numpy as np

from src.chunking import chunk_pages
from src.coverage import coverage_from_vectors, coverage_report
from src.db import init_db, list_subjects, list_topics, save_subjects
from src.embeddings import embed
from src.note_store import init_note_tables, list_notes, load_chunks, save_notes
from src.pdf_reader import extract_pdf
from src.syllabus import parse_syllabus


def main() -> None:
    subjects = parse_syllabus(extract_pdf("data/samples/syllabus.pdf").full_text)
    chunks = chunk_pages(extract_pdf("data/samples/notes_sample.pdf").pages)
    vecs = embed([c.text for c in chunks])

    with tempfile.TemporaryDirectory() as tmp:
        db = Path(tmp) / "test.db"
        init_db(db)
        init_note_tables(db)
        save_subjects(subjects, "syllabus.pdf", db)
        subj = next(s for s in list_subjects(db_path=db) if s["code"] == "BCS301")
        topics = list_topics(subj["id"], db_path=db)

        save_notes(subj["id"], "notes_sample.pdf", chunks, vecs, db)
        save_notes(subj["id"], "notes_sample.pdf", chunks, vecs, db)  # twice: no duplicates

        listed = list_notes(subj["id"], db)
        loaded, loaded_vecs = load_chunks(subj["id"], db)
        print(f"Notes files: {len(listed)}, chunks stored: {listed[0]['chunk_count']}")
        print(f"Loaded {len(loaded)} chunks, vectors shape {loaded_vecs.shape}")

        assert len(listed) == 1, "duplicate notes!"
        assert len(loaded) == len(chunks), "chunk count changed"
        assert np.allclose(loaded_vecs, vecs, atol=1e-6), "vectors changed in storage"

        direct = coverage_report(topics, chunks)
        stored = coverage_from_vectors(topics, loaded, loaded_vecs)
        assert [r.status for r in direct] == [r.status for r in stored], "results differ"
        for r in stored:
            where = f"{r.source} p{r.page}" if r.page else "-"
            print(f"  {r.status:8} {r.score:.2f}  {r.title:16} {where}")
        print("\nAll checks passed.")


if __name__ == "__main__":
    main()
