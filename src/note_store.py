"""SQLite storage for study notes: chunks plus their embeddings."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from src.chunking import Chunk
from src.config import DB_PATH
from src.db import get_conn
from src.embeddings import DIM

SCHEMA = """
CREATE TABLE IF NOT EXISTS notes (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    subject_id INTEGER NOT NULL REFERENCES subjects(id) ON DELETE CASCADE,
    name       TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS note_chunks (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    note_id   INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
    page      INTEGER NOT NULL,
    text      TEXT NOT NULL,
    embedding BLOB NOT NULL
);
"""


@dataclass
class SourcedChunk(Chunk):
    source: str = ""


def init_note_tables(db_path: str | Path = DB_PATH) -> None:
    with get_conn(db_path) as conn:
        conn.executescript(SCHEMA)


def save_notes(subject_id: int, name: str, chunks: list[Chunk], vectors: np.ndarray,
               db_path: str | Path = DB_PATH) -> int:
    """Save one notes file; replaces an earlier upload of the same name."""
    with get_conn(db_path) as conn:
        conn.execute("DELETE FROM notes WHERE subject_id = ? AND name = ?", (subject_id, name))
        cur = conn.execute("INSERT INTO notes (subject_id, name) VALUES (?, ?)", (subject_id, name))
        conn.executemany(
            "INSERT INTO note_chunks (note_id, page, text, embedding) VALUES (?, ?, ?, ?)",
            [(cur.lastrowid, c.page, c.text, np.asarray(v, dtype=np.float32).tobytes())
             for c, v in zip(chunks, vectors)],
        )
        return cur.lastrowid


def list_notes(subject_id: int, db_path: str | Path = DB_PATH) -> list[dict]:
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT n.id, n.name, COUNT(c.id) AS chunk_count "
            "FROM notes n LEFT JOIN note_chunks c ON c.note_id = n.id "
            "WHERE n.subject_id = ? GROUP BY n.id ORDER BY n.name",
            (subject_id,),
        ).fetchall()
    return [dict(r) for r in rows]


def load_chunks(subject_id: int, db_path: str | Path = DB_PATH) -> tuple[list[SourcedChunk], np.ndarray]:
    """All chunks of all notes for a subject, with their embeddings."""
    with get_conn(db_path) as conn:
        rows = conn.execute(
            "SELECT n.name, c.page, c.text, c.embedding FROM note_chunks c "
            "JOIN notes n ON n.id = c.note_id WHERE n.subject_id = ? ORDER BY c.id",
            (subject_id,),
        ).fetchall()
    if not rows:
        return [], np.zeros((0, DIM), dtype=np.float32)
    chunks = [SourcedChunk(page=r["page"], text=r["text"], source=r["name"]) for r in rows]
    vecs = np.vstack([np.frombuffer(r["embedding"], dtype=np.float32) for r in rows])
    return chunks, vecs
