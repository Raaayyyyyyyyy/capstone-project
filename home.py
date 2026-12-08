"""Home dashboard."""
import streamlit as st

from src.db import init_db, list_subjects
from src.note_store import init_note_tables, list_notes
from src.paper_store import init_paper_tables, list_papers

init_db()
init_paper_tables()
init_note_tables()

st.title("📚 AI Study Companion")
st.markdown("##### Know what to study, what your notes miss, and how to spend the time you have left.")

theory = [s for s in list_subjects() if not s["is_lab"] and s["topic_count"] > 0]
rows = [{"Code": s["code"], "Subject": s["name"], "Topics": s["topic_count"],
         "Papers": len(list_papers(s["id"])), "Notes files": len(list_notes(s["id"]))}
        for s in theory]

for col, label, value in zip(
        st.columns(4),
        ("Subjects", "Topics", "Question papers", "Notes files"),
        (len(rows), sum(r["Topics"] for r in rows), sum(r["Papers"] for r in rows),
         sum(r["Notes files"] for r in rows))):
    col.metric(label, value, border=True)


def cards(items: list[tuple[str, str, str, str]]) -> None:
    """One bordered card per (page, title, description, icon)."""
    for col, (page, title, text, icon) in zip(st.columns(len(items)), items):
        with col.container(border=True, height="stretch"):
            st.markdown(f"**{title}**")
            st.caption(text)
            st.page_link(page, label="Open", icon=icon)


st.subheader("Set up")
cards([
    ("pages/1_Syllabus.py", "1. Syllabus", "Upload the PDF to get your subjects and topics.",
     ":material/menu_book:"),
    ("pages/2_Papers.py", "2. Question papers", "Add previous-year papers to match questions to topics.",
     ":material/description:"),
    ("pages/4_Notes.py", "3. Notes", "Add your notes to see what they cover and miss.",
     ":material/note_stack:"),
])

st.subheader("Study")
cards([
    ("pages/3_Importance.py", "Topic importance", "See which topics carry the most marks.",
     ":material/bar_chart:"),
    ("pages/5_Assistant.py", "Study assistant", "Ask questions and get answers cited from your notes.",
     ":material/forum:"),
    ("pages/6_Plan.py", "Exam plan", "Get a day-by-day plan for the time you have.",
     ":material/calendar_month:"),
    ("pages/7_Quiz.py", "Practice quiz", "Test yourself on any topic.",
     ":material/quiz:"),
])

st.subheader("Your subjects")
if rows:
    st.dataframe(rows, hide_index=True)
else:
    st.info("Nothing saved yet. Start by uploading your syllabus.")
