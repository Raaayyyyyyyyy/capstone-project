import streamlit as st

from src.db import init_db, list_subjects
from src.note_store import init_note_tables, list_notes
from src.paper_store import init_paper_tables, list_papers

st.set_page_config(page_title="AI Study Companion", page_icon="📚", layout="wide")
st.title("📚 AI-Powered Intelligent Study Companion")
st.write("Upload your syllabus, past papers and notes, then find out what to study and in what order.")
init_db()
init_paper_tables()
init_note_tables()

st.subheader("Get started")
st.page_link("pages/1_Syllabus.py", label="1. Upload your syllabus", icon="📘")
st.page_link("pages/2_Papers.py", label="2. Add previous-year question papers", icon="📝")
st.page_link("pages/4_Notes.py", label="3. Add your study notes", icon="🗒️")

st.subheader("Study")
st.page_link("pages/3_Importance.py", label="See which topics matter most", icon="📊")
st.page_link("pages/5_Assistant.py", label="Ask questions about your notes", icon="💬")
st.page_link("pages/6_Plan.py", label="Build an exam preparation plan", icon="🗓️")
st.page_link("pages/7_Quiz.py", label="Take a practice quiz", icon="❓")

theory = [s for s in list_subjects() if not s["is_lab"] and s["topic_count"] > 0]
st.subheader("Your subjects")
if not theory:
    st.info("Nothing saved yet. Start with your syllabus.")
else:
    st.dataframe(
        [{"Code": s["code"], "Subject": s["name"], "Topics": s["topic_count"],
          "Papers": len(list_papers(s["id"])), "Notes files": len(list_notes(s["id"]))}
         for s in theory],
        hide_index=True,
    )
