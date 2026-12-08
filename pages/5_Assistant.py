import streamlit as st

from src.db import init_db, list_subjects
from src.llm import LLMError
from src.note_store import init_note_tables, load_chunks
from src.rag import answer

st.set_page_config(page_title="Study assistant", page_icon="💬", layout="wide")
st.title("💬 Study Assistant")
init_db()
init_note_tables()

theory = [s for s in list_subjects() if not s["is_lab"] and s["topic_count"] > 0]
if not theory:
    st.info("Save a syllabus first on the Syllabus page.")
    st.stop()

subject = st.selectbox("Subject", theory, format_func=lambda s: f"{s['code']} - {s['name']}")
chunks, vecs = load_chunks(subject["id"])
if not chunks:
    st.info("No notes saved for this subject yet. Upload some on the Notes page.")
    st.stop()

st.caption("Answers come only from your uploaded notes. Check the cited pages before relying on them.")

# One conversation per subject, kept for this browser session.
history = st.session_state.setdefault(f"chat_{subject['code']}", [])


def show(turn: dict) -> None:
    with st.chat_message("user"):
        st.write(turn["question"])
    with st.chat_message("assistant"):
        st.markdown(turn["answer"].text)
        if turn["answer"].sources:
            with st.expander("Sources from your notes"):
                for s in turn["answer"].sources:
                    st.markdown(f"**[{s.number}] {s.source}, page {s.page}** · match {s.score:.2f}")
                    st.text(s.text)


for turn in history:
    show(turn)

question = (st.chat_input("Ask about your notes") or "").strip()
if question:
    previous = history[-1]["question"] if history else ""
    try:
        with st.spinner("Searching your notes..."):
            result = answer(question, chunks, vecs, previous)
    except LLMError as e:
        st.error(str(e))
    else:
        history.append({"question": question, "answer": result})
        show(history[-1])

if history and st.button("Clear chat"):
    history.clear()
    st.rerun()
