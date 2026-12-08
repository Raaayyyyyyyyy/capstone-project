import streamlit as st

from src.db import init_db, list_subjects, list_topics
from src.llm import LLMError
from src.note_store import init_note_tables, load_chunks
from src.quiz import generate_quiz, grade, material_for_topic

st.title("❓ Practice Quiz")
st.caption("Multiple choice questions on any topic, marked instantly.")
init_db()
init_note_tables()

theory = [s for s in list_subjects() if not s["is_lab"] and s["topic_count"] > 0]
if not theory:
    st.info("Save a syllabus first on the Syllabus page.")
    st.stop()

subject = st.selectbox("Subject", theory, format_func=lambda s: f"{s['code']} - {s['name']}")
topic = st.selectbox("Topic", list_topics(subject["id"]),
                     format_func=lambda t: f"[{t['unit']}] {t['title']}")
n = st.slider("Number of questions", 3, 10, 5)

if st.button("Generate quiz", type="primary"):
    try:
        with st.spinner("Writing questions..."):
            chunks, vecs = load_chunks(subject["id"])
            material, source = material_for_topic(topic, chunks, vecs)
            quiz = generate_quiz(material, topic["title"], n)
        st.session_state["quiz_id"] = st.session_state.get("quiz_id", 0) + 1
        st.session_state["quiz"] = {"id": st.session_state["quiz_id"], "quiz": quiz,
                                    "source": source, "topic": topic["title"]}
    except LLMError as e:
        st.error(str(e))

state = st.session_state.get("quiz")
if state:
    qid, quiz = state["id"], state["quiz"]
    st.divider()
    st.caption(f"{len(quiz)} questions on {state['topic']}, written from {state['source']}.")
    with st.form(f"quiz_form_{qid}"):
        picks = [st.radio(f"{i}. {q.question}", q.options, index=None, key=f"q_{qid}_{i}")
                 for i, q in enumerate(quiz, 1)]
        submitted = st.form_submit_button("Submit answers")
    if submitted:
        answers = [None if p is None else q.options.index(p) for p, q in zip(picks, quiz)]
        st.session_state[f"result_{qid}"] = grade(quiz, answers)

    result = st.session_state.get(f"result_{qid}")
    if result:
        st.subheader(f"Score: {result['score']} / {result['total']}")
        if result["score"] < 0.6 * result["total"]:
            st.warning(f"Worth revisiting **{state['topic']}** before the exam.")
        for i, d in enumerate(result["details"], 1):
            mark = "✅" if d["ok"] else "❌"
            with st.expander(f"{mark} Question {i}", expanded=not d["ok"]):
                st.write(d["question"])
                st.write(f"Your answer: {d['your'] or 'not answered'}")
                st.write(f"Correct answer: **{d['correct']}**")
                if d["explanation"]:
                    st.caption(d["explanation"])
