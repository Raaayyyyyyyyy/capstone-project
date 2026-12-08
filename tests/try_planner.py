"""Manual check: python -m tests.try_planner"""
import pandas as pd

from src.planner import build_plan

df = pd.DataFrame([
    {"title": "Trees",                "importance": 93.9,  "questions": 5, "status": "Missing"},
    {"title": "Stacks",               "importance": 100.0, "questions": 6, "status": "Covered"},
    {"title": "Sorting Algorithms",   "importance": 82.8,  "questions": 5, "status": "Covered"},
    {"title": "Graph Representation", "importance": 54.4,  "questions": 2, "status": "Missing"},
    {"title": "Heaps",                "importance": 0.0,   "questions": 0, "status": "Missing"},
])

plan = build_plan(df, days=4, hours_per_day=3)
print(plan.rows[["Day", "Topic", "Hours"]].to_string(index=False))

study = plan.rows[plan.rows["Day"] < 4]
hours = dict(zip(study["Topic"], study.groupby("Topic")["Hours"].sum()[study["Topic"]]))
assert abs(study["Hours"].sum() - 9.0) < 1e-9, "study hours must equal 3 days x 3 h"
assert plan.rows.groupby("Day")["Hours"].sum().max() <= 3.0 + 1e-9, "a day is overfull"
assert hours["Trees"] > hours["Stacks"], "missing topic should outrank covered topic"
assert (plan.rows["Day"] == 4).sum() == 1, "day 4 should be the revision day"

tiny = build_plan(df, days=1, hours_per_day=1)
print(f"\n1 day x 1 h: scheduled {tiny.total_hours} h, skipped {tiny.skipped}")
assert abs(tiny.total_hours - 1.0) < 1e-9 and len(tiny.skipped) == 3
print("\nAll checks passed.")
