"""Topic frequency and importance scoring."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.config import DB_PATH
from src.db import get_conn

# How much each signal counts (they sum to 1.0). Change these to tune the score.
W_MARKS = 0.5   # share of total exam marks the topic carried
W_RECUR = 0.3   # fraction of papers the topic appeared in
W_FREQ = 0.2    # number of separate questions

HIGH, MEDIUM = 60, 30

STATS_SQL = """
SELECT t.id AS topic_id, t.unit, t.title,
       COUNT(q.id)                   AS questions,
       COALESCE(SUM(q.marks), 0)     AS marks,
       COUNT(DISTINCT q.paper_id)    AS papers
FROM topics t
LEFT JOIN questions q ON q.topic_id = t.id
WHERE t.subject_id = ?
GROUP BY t.id
ORDER BY t.id
"""


def _norm(s: pd.Series) -> pd.Series:
    """Scale to 0..1 by dividing by the best value."""
    top = s.max()
    return s / top if top > 0 else s * 0.0


def _tier(row) -> str:
    if row["questions"] == 0:
        return "Not asked"
    if row["importance"] >= HIGH:
        return "High"
    if row["importance"] >= MEDIUM:
        return "Medium"
    return "Low"


def compute_importance(stats: pd.DataFrame, n_papers: int) -> pd.DataFrame:
    """Add importance (0-100) and priority columns; sorted most important first."""
    df = stats.copy()
    marks_part = _norm(df["marks"]) if df["marks"].max() > 0 else _norm(df["questions"])
    recurrence = df["papers"] / n_papers if n_papers else df["papers"] * 0.0
    df["importance"] = (
        100 * (W_MARKS * marks_part + W_RECUR * recurrence + W_FREQ * _norm(df["questions"]))
    ).round(1)
    df["priority"] = df.apply(_tier, axis=1)
    return df.sort_values(["importance", "marks"], ascending=False, kind="stable").reset_index(drop=True)


def score_topics(subject_id: int, db_path: str | Path = DB_PATH) -> tuple[pd.DataFrame, int]:
    """Return (scored topic table, number of papers) for one subject."""
    with get_conn(db_path) as conn:
        stats = pd.read_sql_query(STATS_SQL, conn, params=(subject_id,))
        n_papers = conn.execute(
            "SELECT COUNT(*) FROM papers WHERE subject_id = ?", (subject_id,)
        ).fetchone()[0]
    return compute_importance(stats, n_papers), n_papers
