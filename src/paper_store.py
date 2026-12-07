"""SQLite storage for question papers, questions and their topic matches."""
from __future__ import annotations

from pathlib import Path

from src.config import DB_PATH
from src.db import get_conn
from src.matching import Match
from src.papers import Question

SCHEMA = """
CREATE TABLE IF NOT EXISTS papers (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    name       TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS questions (
    id       INTEGER PRIMARY KEY AUTOINCREMENT,
    paper_id INTEGER NOT NULL REFERENCES papers(id) ON DELETE CASCADE,
    label    TEXT NOT NULL,
    text     TEXT NOT NULL,
    marks    INTEGER,
    topic_id INTEGER REFERENCES topics(id) ON DELETE SET NULL,
    score    REAL
);
"""


def init_paper_tables(db_path: str | Path = DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.executescript(SCHEMA)


def save_paper(subject_id: int, name: str, questions: list[Question],
               matches: list[Match], db_path: str | Path = DB_PATH) -> int:
    """Save one paper with its questions; replaces a paper of the same name."""
    with get_conn(db_path) as conn:
        conn.execute("DELETE FROM papers WHERE subject_id = ? AND name = ?", (subject_id, name))
        cur = conn.execute("INSERT INTO papers (subject_id, name) VALUES (?, ?)", (subject_id, name))
        paper_id = cur.lastrowid
        conn.executemany(
            "INSERT INTO questions (paper_id, label, text, marks, topic_id, score) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            [(paper_id, q.label, q.text, q.marks, m.topic_id, m.score)
             for q, m in zip(questions, matches)],
        )
    return paper_id


def list_papers(subject_id: int, db_path: str | Path = DB_PATH) -> list[dict]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT p.id, p.name, COUNT(q.id) AS question_count "
            "FROM papers p LEFT JOIN questions q ON q.paper_id = p.id "
            "WHERE p.subject_id = ? GROUP BY p.id ORDER BY p.name",
            (subject_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def list_questions(paper_id: int, db_path: str | Path = DB_PATH) -> list[dict]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT q.label, q.marks, t.unit, t.title AS topic, q.score, q.text "
            "FROM questions q LEFT JOIN topics t ON t.id = q.topic_id "
            "WHERE q.paper_id = ? ORDER BY q.id",
            (paper_id,),
        ).fetchall()
    return [dict(r) for r in rows]
