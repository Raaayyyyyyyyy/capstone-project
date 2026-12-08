import streamlit as st

from src.db import init_db, list_subjects
from src.paper_store import init_paper_tables
from src.scoring import W_FREQ, W_MARKS, W_RECUR, score_topics

st.title("📊 Topic Importance")
st.caption("Topics ranked by how heavily past papers examined them.")
init_db()
init_paper_tables()

theory = [s for s in list_subjects() if not s["is_lab"] and s["topic_count"] > 0]
if not theory:
    st.info("Save a syllabus first on the Syllabus page.")
    st.stop()

subject = st.selectbox(
    "Subject", theory, format_func=lambda s: f"{s['code']} - {s['name']}"
)
df, n_papers = score_topics(subject["id"])
if n_papers == 0:
    st.info("No papers saved for this subject yet. Upload some on the Papers page.")
    st.stop()

st.caption(f"Based on {n_papers} papers and {int(df['questions'].sum())} questions.")
st.bar_chart(df, x="title", y="importance", x_label="", y_label="Importance", color="#4F46E5",
             sort="-importance", horizontal=True, height=max(300, 34 * len(df)))

table = df[["unit", "title", "questions", "marks", "papers", "importance", "priority"]].rename(
    columns={"unit": "Unit", "title": "Topic", "questions": "Questions", "marks": "Marks",
             "papers": "Papers", "importance": "Importance", "priority": "Priority"}
)
st.dataframe(
    table,
    hide_index=True,
    column_config={
        "Importance": st.column_config.ProgressColumn(
            "Importance", min_value=0, max_value=100, format="%.0f"
        )
    },
)

with st.expander("How is importance calculated?"):
    st.markdown(
        f"Each signal is scaled against the best topic, then combined:\n\n"
        f"- **{W_MARKS:.0%} marks**: share of exam marks the topic carried\n"
        f"- **{W_RECUR:.0%} recurrence**: fraction of papers it appeared in\n"
        f"- **{W_FREQ:.0%} question count**: number of separate questions\n\n"
        "Topics never asked are labelled *Not asked*, not *Low*: past papers "
        "show what was asked, not what can never be asked."
    )
