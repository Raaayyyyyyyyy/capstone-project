import pandas as pd
import streamlit as st

from src.db import init_db, list_subjects, list_topics
from src.matching import match_questions
from src.paper_store import init_paper_tables, list_papers, list_questions, save_paper
from src.papers import split_questions
from src.pdf_reader import extract_pdf

st.title("📝 Question Papers")
st.caption("Upload previous-year papers. Each question is matched to a syllabus topic.")
init_db()
init_paper_tables()

theory = [s for s in list_subjects() if not s["is_lab"] and s["topic_count"] > 0]
if not theory:
    st.info("Save a syllabus first on the Syllabus page.")
    st.stop()

subject = st.selectbox(
    "Subject these papers belong to",
    theory,
    format_func=lambda s: f"{s['code']} - {s['name']}",
)
topics = list_topics(subject["id"])

files = st.file_uploader("Upload previous-year papers (PDF)", type="pdf",
                         accept_multiple_files=True)
if files and st.button("Analyze and save", type="primary"):
    with st.spinner("Reading papers and matching questions (first run loads the model)..."):
        for f in files:
            doc = extract_pdf(f.getvalue(), name=f.name)
            if doc.is_empty:
                st.error(f"{f.name}: no text found (scanned PDF?).")
                continue
            qs = split_questions(doc.full_text)
            if not qs:
                st.warning(f"{f.name}: no questions recognised in this layout.")
                continue
            ms = match_questions([q.text for q in qs], topics)
            save_paper(subject["id"], f.name, qs, ms)
            st.success(f"{f.name}: {len(qs)} questions matched to topics.")

st.divider()
papers = list_papers(subject["id"])
if not papers:
    st.info("No papers saved for this subject yet.")
for p in papers:
    with st.expander(f"{p['name']} - {p['question_count']} questions"):
        df = pd.DataFrame(list_questions(p["id"]))
        df["score"] = df["score"].round(2)
        df.columns = ["Q", "Marks", "Unit", "Topic", "Match", "Question"]
        st.dataframe(df, hide_index=True)
