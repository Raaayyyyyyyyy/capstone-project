import streamlit as st

from src.db import init_db, list_subjects
from src.planner import build_plan, gather

st.title("🗓️ Exam Preparation Plan")
st.caption("A day-by-day plan based on topic importance and your notes.")
init_db()

theory = [s for s in list_subjects() if not s["is_lab"] and s["topic_count"] > 0]
if not theory:
    st.info("Save a syllabus first on the Syllabus page.")
    st.stop()

subject = st.selectbox("Subject", theory, format_func=lambda s: f"{s['code']} - {s['name']}")
c1, c2 = st.columns(2)
days = c1.slider("Days until the exam", 1, 30, 7)
hours_per_day = c2.slider("Study hours per day", 1.0, 12.0, 3.0, 0.5)

df, n_papers, has_notes = gather(subject["id"])
if n_papers == 0:
    st.warning("No past papers saved for this subject, so topics can't be ranked by exam "
               "importance and time is split evenly. Upload papers on the Papers page.")
if not has_notes:
    st.info("No notes saved for this subject, so every topic is treated as needing full study. "
            "Upload notes on the Notes page to personalize the plan.")

plan = build_plan(df, days, hours_per_day)
if plan.rows.empty:
    st.error("That is not enough time to plan any topic. Add days or hours.")
    st.stop()

m1, m2, m3 = st.columns(3)
m1.metric("Hours scheduled", f"{plan.total_hours:g}")
m2.metric("Topics in plan", plan.rows[plan.rows['Day'] < days]['Topic'].nunique() if days >= 3
          else plan.rows['Topic'].nunique())
m3.metric("Topics skipped", len(plan.skipped))
if plan.skipped:
    st.warning("Not enough time for: " + ", ".join(plan.skipped)
               + ". Add days or hours to include them.")

for day, grp in plan.rows.groupby("Day"):
    with st.container(border=True):
        st.subheader(f"Day {day}  ·  {grp['Hours'].sum():g} h")
        for r in grp.itertuples():
            st.markdown(f"- **{r.Topic}**: {r.Hours:g} h  \n  *{r.Why}*  \n  {r.Task}")

st.download_button("Download plan (CSV)", plan.rows.to_csv(index=False),
                   file_name=f"study_plan_{subject['code']}.csv", mime="text/csv")
