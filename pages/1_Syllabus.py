import pandas as pd
import streamlit as st

from src.db import init_db, list_subjects, list_topics, save_subjects
from src.pdf_reader import extract_pdf
from src.syllabus import parse_syllabus

st.set_page_config(page_title="Syllabus", page_icon="📘", layout="wide")
st.title("📘 Syllabus")
init_db()

uploaded = st.file_uploader("Upload your syllabus PDF", type="pdf")
if uploaded and st.button("Parse and save", type="primary"):
    doc = extract_pdf(uploaded.getvalue(), name=uploaded.name)
    if doc.is_empty:
        st.error("No text found. This may be a scanned PDF (images only).")
    else:
        subjects = parse_syllabus(doc.full_text)
        if not subjects:
            st.warning("No subjects were recognised in this PDF.")
        else:
            save_subjects(subjects, uploaded.name)
            st.success(f"Saved {len(subjects)} subjects from {uploaded.name}.")

st.divider()

all_subjects = list_subjects()
theory = [s for s in all_subjects if not s["is_lab"]]

if not theory:
    st.info("No syllabus saved yet. Upload a PDF above.")
else:
    st.caption(f"{len(theory)} theory subjects saved "
               f"({len(all_subjects) - len(theory)} labs skipped).")
    chosen = st.selectbox(
        "Subject",
        theory,
        format_func=lambda s: f"{s['code']} - {s['name']} ({s['topic_count']} topics)",
    )
    topics = list_topics(chosen["id"])
    if topics:
        df = pd.DataFrame(topics)[["unit", "title", "subtopics"]]
        df.columns = ["Unit", "Topic", "Subtopics"]
        st.dataframe(df, hide_index=True)
    else:
        st.warning("This subject has no parsed topics.")
