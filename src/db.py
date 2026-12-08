"""SQLite storage for subjects and topics."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from src.config import DB_PATH
from src.syllabus import Subject

SCHEMA = """
CREATE TABLE IF NOT EXISTS subjects (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    code        TEXT NOT NULL UNIQUE,
    name        TEXT NOT NULL,
    is_lab      INTEGER NOT NULL DEFAULT 0,
    source_file TEXT
);
CREATE TABLE IF NOT EXISTS topics (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    unit       TEXT NOT NULL,
    title      TEXT NOT NULL,
    subtopics  TEXT NOT NULL DEFAULT ''
);
"""


@contextmanager
def get_conn(db_path: str | Path = DB_PATH):
    """Open a connection, commit on success, roll back on error, always close."""
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | Path = DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.executescript(SCHEMA)


def save_subjects(subjects: list[Subject], source_file: str,
                  db_path: str | Path = DB_PATH) -> int:
    """Insert or update subjects and topics, matched by subject code.

    Existing rows are updated in place, so saved papers and notes survive a
    syllabus re-upload. A topic keeps its id while its unit and title are unchanged.
    """
    with get_conn(db_path) as conn:
        for s in subjects:
            conn.execute(
                "INSERT INTO subjects (code, name, is_lab, source_file) VALUES (?, ?, ?, ?) "
                "ON CONFLICT(code) DO UPDATE SET name = excluded.name, "
                "is_lab = excluded.is_lab, source_file = excluded.source_file",
                (s.code, s.name, int(s.is_lab), source_file),
            )
            subject_id = conn.execute(
                "SELECT id FROM subjects WHERE code = ?", (s.code,)).fetchone()[0]
            _sync_topics(conn, subject_id, s.topics)
    return len(subjects)


def _sync_topics(conn: sqlite3.Connection, subject_id: int, topics: list) -> None:
    """Make the stored topics match `topics`, reusing ids where unit and title match."""
    old: dict[tuple[str, str], list[int]] = {}
    for r in conn.execute(
            "SELECT id, unit, title FROM topics WHERE subject_id = ? ORDER BY id", (subject_id,)):
        old.setdefault((r["unit"], r["title"]), []).append(r["id"])

    for t in topics:
        ids = old.get((t.unit, t.title))
        if ids:
            conn.execute("UPDATE topics SET subtopics = ? WHERE id = ?", (t.subtopics, ids.pop(0)))
        else:
            conn.execute(
                "INSERT INTO topics (subject_id, unit, title, subtopics) VALUES (?, ?, ?, ?)",
                (subject_id, t.unit, t.title, t.subtopics))

    conn.executemany("DELETE FROM topics WHERE id = ?",
                     [(i,) for ids in old.values() for i in ids])


def list_subjects(db_path: str | Path = DB_PATH) -> list[dict]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT s.id, s.code, s.name, s.is_lab, COUNT(t.id) AS topic_count "
            "FROM subjects s LEFT JOIN topics t ON t.subject_id = s.id "
            "GROUP BY s.id ORDER BY s.code"
        ).fetchall()
    return [dict(r) for r in rows]


def list_topics(subject_id: int, db_path: str | Path = DB_PATH) -> list[dict]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT id, unit, title, subtopics FROM topics WHERE subject_id = ? ORDER BY id",
            (subject_id,),
        ).fetchall()
    return [dict(r) for r in rows]
