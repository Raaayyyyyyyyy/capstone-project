import pandas as pd
import streamlit as st

from src.chunking import chunk_pages
from src.coverage import COVERED, PARTIAL, coverage_from_vectors
from src.db import init_db, list_subjects, list_topics
from src.embeddings import embed
from src.note_store import init_note_tables, list_notes, load_chunks, save_notes
from src.paper_store import init_paper_tables
from src.pdf_reader import extract_pdf
from src.scoring import score_topics

st.title("🗒️ Notes Coverage")
st.caption("See which syllabus topics your notes cover, partly cover or miss.")
init_db()
init_paper_tables()
init_note_tables()

theory = [s for s in list_subjects() if not s["is_lab"] and s["topic_count"] > 0]
if not theory:
    st.info("Save a syllabus first on the Syllabus page.")
    st.stop()

subject = st.selectbox(
    "Subject these notes belong to", theory,
    format_func=lambda s: f"{s['code']} - {s['name']}",
)
topics = list_topics(subject["id"])

files = st.file_uploader("Upload your study notes (PDF)", type="pdf", accept_multiple_files=True)
if files and st.button("Analyze and save", type="primary"):
    with st.spinner("Reading notes and building embeddings..."):
        for f in files:
            doc = extract_pdf(f.getvalue(), name=f.name)
            if doc.is_empty:
                st.error(f"{f.name}: no text found (scanned or handwritten notes?).")
                continue
            chunks = chunk_pages(doc.pages)
            if not chunks:
                st.warning(f"{f.name}: no usable text chunks.")
                continue
            save_notes(subject["id"], f.name, chunks, embed([c.text for c in chunks]))
            st.success(f"{f.name}: {len(doc.pages)} pages, {len(chunks)} chunks saved.")

st.divider()
notes = list_notes(subject["id"])
if not notes:
    st.info("No notes saved for this subject yet.")
    st.stop()

chunks, vecs = load_chunks(subject["id"])
st.caption(f"{len(notes)} notes file(s), {len(chunks)} chunks.")

c1, c2 = st.columns(2)
covered = c1.slider("Covered at or above", 0.0, 1.0, COVERED, 0.01)
partial = c2.slider("Partial at or above", 0.0, 1.0, PARTIAL, 0.01)
report = coverage_from_vectors(topics, chunks, vecs, covered, partial)

imp, n_papers = score_topics(subject["id"])
imp_map = dict(zip(imp["topic_id"], imp["importance"])) if n_papers else {}

rows = [{
    "Unit": r.unit, "Topic": r.title, "Status": r.status, "Match": round(r.score, 2),
    "Importance": imp_map.get(r.topic_id),
    "Found in": f"{r.source} p{r.page}" if r.page else "",
} for r in report]

m1, m2, m3 = st.columns(3)
for col, label in zip((m1, m2, m3), ("Covered", "Partial", "Missing")):
    col.metric(label, sum(r["Status"] == label for r in rows))

gaps = sorted((r for r in rows if r["Status"] != "Covered"),
              key=lambda r: -(r["Importance"] or 0))
if gaps:
    st.subheader("Study these first")
    if not n_papers:
        st.caption("Upload question papers to rank these gaps by exam importance.")
    for r in gaps:
        extra = f" (importance {r['Importance']:.0f})" if r["Importance"] is not None else ""
        st.write(f"- **{r['Topic']}** (Unit {r['Unit']}): {r['Status']}{extra}")
else:
    st.success("Your notes cover every topic at these thresholds.")

st.subheader("All topics")
st.dataframe(pd.DataFrame(rows), hide_index=True)

for r in report:
    if r.status != "Missing":
        with st.expander(f"Evidence for {r.title} ({r.status})"):
            st.caption(f"{r.source} page {r.page}, match {r.score:.2f}")
            st.write(r.evidence)
