"""Exam preparation plan from topic importance and notes coverage (no LLM needed)."""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from src.coverage import COVERED, PARTIAL, coverage_from_vectors
from src.db import list_topics
from src.note_store import init_note_tables, load_chunks
from src.paper_store import init_paper_tables
from src.scoring import score_topics

# How much of a topic's importance still needs study, given what the notes cover.
GAP = {"Missing": 1.0, "Partial": 0.6, "Covered": 0.3, "Unknown": 1.0}
FLOOR = 10.0   # topics never asked still get a small share
STEP = 0.5     # plan in half-hour blocks

TASK = {
    "Missing": "Learn it from class material or a textbook, write short notes, then solve past questions.",
    "Partial": "Fill the gaps in your notes, then solve past questions.",
    "Covered": "Revise your notes and practise past questions.",
    "Unknown": "Study the topic and solve past questions (upload notes to personalize).",
}
COVERAGE_TEXT = {
    "Missing": "not in your notes",
    "Partial": "only partly in your notes",
    "Covered": "already in your notes",
    "Unknown": "notes not uploaded",
}
COLUMNS = ["Day", "Topic", "Hours", "Why", "Task"]


@dataclass
class Plan:
    rows: pd.DataFrame      # Day, Topic, Hours, Why, Task
    skipped: list[str]      # topics dropped because there was not enough time
    total_hours: float      # hours actually scheduled


def gather(subject_id: int, covered: float = COVERED, partial: float = PARTIAL):
    """Importance table + notes status for one subject. Returns (df, n_papers, has_notes)."""
    init_paper_tables()
    init_note_tables()
    df, n_papers = score_topics(subject_id)
    chunks, vecs = load_chunks(subject_id)
    if len(chunks):
        report = coverage_from_vectors(list_topics(subject_id), chunks, vecs, covered, partial)
        status = {c.topic_id: c.status for c in report}
        df["status"] = df["topic_id"].map(status).fillna("Unknown")
    else:
        df["status"] = "Unknown"
    return df, n_papers, bool(len(chunks))


def _why(r) -> str:
    asked = ("not asked in past papers" if r.questions == 0
             else f"importance {r.importance:.0f}, {r.questions} past question(s)")
    return f"{asked}; {COVERAGE_TEXT[r.status]}"


def build_plan(df: pd.DataFrame, days: int, hours_per_day: float, step: float = STEP) -> Plan:
    """df needs columns: title, importance, questions, status."""
    if df.empty or days < 1 or hours_per_day <= 0:
        return Plan(pd.DataFrame(columns=COLUMNS), [], 0.0)

    revision = days >= 3                      # keep the last day for practice
    study_days = days - 1 if revision else days
    budget = int(study_days * hours_per_day / step + 1e-9) * step
    if budget < step:
        return Plan(pd.DataFrame(columns=COLUMNS), df["title"].tolist(), 0.0)

    d = df.reset_index(drop=True).copy()
    d["weight"] = [max(float(r.importance), FLOOR) * GAP[r.status] for r in d.itertuples()]
    d = d.sort_values("weight", ascending=False, kind="stable").reset_index(drop=True)

    keep = max(1, int(budget // step))        # can't give every topic a block if time is short
    skipped = d["title"].iloc[keep:].tolist()
    d = d.iloc[:keep].copy()

    raw = budget * d["weight"] / d["weight"].sum()
    hours = ((raw / step).round() * step).clip(lower=step)
    total = float(hours.sum())
    for _ in range(10_000):                   # nudge rounding until the total equals the budget
        if abs(total - budget) < step / 2:
            break
        if total > budget:
            candidates = (hours - raw)[hours > step]
            if candidates.empty:
                break
            hours[candidates.idxmax()] -= step
            total -= step
        else:
            hours[(raw - hours).idxmax()] += step
            total += step
    d["hours"] = hours

    rows = []
    day, free = 1, float(hours_per_day)
    for r in d.itertuples():
        left = float(r.hours)
        while left > 1e-9:
            if free <= 1e-9:
                day += 1
                free = float(hours_per_day)
            take = min(left, free)
            rows.append({"Day": day, "Topic": r.title, "Hours": take,
                         "Why": _why(r), "Task": TASK[r.status]})
            left -= take
            free -= take

    if revision:
        top = df.sort_values("importance", ascending=False)
        names = (top["title"].head(3).tolist() if df["importance"].max() > 0
                 else df["title"].head(3).tolist())
        rows.append({"Day": days, "Topic": "Revision and timed past-paper practice",
                     "Hours": float(hours_per_day),
                     "Why": "Consolidate the highest-scoring topics",
                     "Task": "Redo past questions on: " + ", ".join(names) + ". Time yourself."})

    return Plan(pd.DataFrame(rows, columns=COLUMNS), skipped, total)
