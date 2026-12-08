"""Entry point: page setup and sidebar navigation."""
import streamlit as st

st.set_page_config(page_title="AI Study Companion", page_icon="📚", layout="wide")

page = st.navigation({
    "": [st.Page("home.py", title="Home", icon=":material/home:", default=True)],
    "Set up": [
        st.Page("pages/1_Syllabus.py", title="Syllabus", icon=":material/menu_book:"),
        st.Page("pages/2_Papers.py", title="Question papers", icon=":material/description:"),
        st.Page("pages/4_Notes.py", title="Notes coverage", icon=":material/note_stack:"),
    ],
    "Study": [
        st.Page("pages/3_Importance.py", title="Topic importance", icon=":material/bar_chart:"),
        st.Page("pages/5_Assistant.py", title="Study assistant", icon=":material/forum:"),
        st.Page("pages/6_Plan.py", title="Exam plan", icon=":material/calendar_month:"),
        st.Page("pages/7_Quiz.py", title="Practice quiz", icon=":material/quiz:"),
    ],
})
page.run()
