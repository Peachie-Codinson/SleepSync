# preprocess/ics_task_estimator.py
from datetime import datetime, timedelta
import re
from typing import List, Dict

# Heuristic: hours per day left until due
HOURS_PER_DAY_LEFT = {
    1: 3.0,   # tomorrow → 3h
    2: 2.0,
    3: 1.5,
    4: 1.2,
    5: 1.0,
    6: 0.8,
    7: 0.6,
    8: 0.5,   # next week
    9: 0.4,
    10: 0.4,
    11: 0.3,
    12: 0.3,
    13: 0.3,
    14: 0.2,
}

COURSE_LOAD = {
    "CS": 1.5, "MATH": 1.3, "PHYS": 1.4, "ENG": 1.0, "HIST": 0.8
}

def estimate_task_hours_from_ics(events: List[object], current_date: datetime = None) -> List[Dict]:
    """
    Scan Canvas events and estimate hours for tasks due in the next 14 days.
    If nothing this week → automatically include next week.
    """
    if current_date is None:
        current_date = datetime.now()

    tasks = []
    now = current_date
    week_start = now - timedelta(days=now.weekday())  # Monday 00:00
    next_week_start = week_start + timedelta(days=7)

    for ev in events:
        summary = getattr(ev, "summary", "") or ""
        if not any(kw in summary.lower() for kw in ["due", "assignment", "quiz", "project", "exam"]):
            continue

        dtstart = getattr(ev, "dtstart", None)
        if not dtstart:
            continue
        due_date = dtstart.dt
        if isinstance(due_date, datetime):
            due_date = due_date.date()

        days_left = (due_date - now.date()).days
        if days_left < 1 or days_left > 14:
            continue  # only next 14 days

        # Base hours
        base_hours = HOURS_PER_DAY_LEFT.get(days_left, 0.2)

        # Course multiplier
        course_code = re.search(r"\b([A-Z]{2,4})\b", summary)
        multiplier = COURSE_LOAD.get(course_code.group(0).upper() if course_code else "", 1.0)

        est_hours = round(base_hours * multiplier, 1)
        if est_hours < 0.3:
            est_hours = 0.3

        tasks.append({
            "name": summary.strip()[:60],
            "hours": est_hours,
            "due": due_date.strftime("%a %b %d"),
            "days_left": days_left
        })

    # Dedupe
    seen = {}
    for t in tasks:
        key = t["name"]
        if key not in seen or t["days_left"] < seen[key]["days_left"]:
            seen[key] = t
    unique = list(seen.values())
    unique.sort(key=lambda x: x["days_left"])

    # If no tasks this week → show next week
    this_week = [t for t in unique if t["days_left"] <= 7]
    next_week = [t for t in unique if t["days_left"] > 7]

    if not this_week and next_week:
        st.info(f"No assignments due **this week**. Using **{len(next_week)} tasks from next week**.")
        return next_week[:5]  # limit to 5 to avoid overload

    return this_week or next_week[:3]  # fallback