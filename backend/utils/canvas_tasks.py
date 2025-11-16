import datetime
from ics import Calendar
import uuid
from models.events import Event


# ----------------------------------------------------
# NORMALIZE ICS DATETIME (handles ALL ICS formats)
# ----------------------------------------------------
def normalize_dt(dt):
    """
    Converts ICS/arrow datetime to naive Python ISO string.
    Handles:
    - all-day VALUE=DATE deadlines
    - timezone-aware
    - midnight end dates
    """
    if dt is None:
        return None

    # All-day (VALUE=DATE)
    if hasattr(dt, "date") and not hasattr(dt, "datetime"):
        d = dt.date()
        final = datetime.datetime(d.year, d.month, d.day, 23, 59)
        return final.isoformat()

    # Arrow object → Python datetime
    if hasattr(dt, "datetime"):
        dt = dt.datetime

    # Remove timezone
    if dt.tzinfo:
        dt = dt.replace(tzinfo=None)

    return dt.isoformat()


# ----------------------------------------------------
# CLASSIFIER
# ----------------------------------------------------
def classify_event(title: str) -> str:
    t = title.lower().strip()

    if t.startswith("cp "):
        return "quick_task"

    if "survey" in t:
        return "survey"

    if "notebook" in t:
        return "notebook"

    if "prelab" in t:
        return "prelab"

    if "lab assignment" in t:
        return "lab"

    if "lab" in t:
        return "lab"

    if "homework" in t or " hw" in t or t.startswith("hw "):
        return "homework"

    if "quiz" in t:
        return "quiz"

    if "exam" in t or "midterm" in t or "final exam" in t:
        return "exam"

    if "proposal" in t:
        return "proposal"

    if "team" in t:
        return "team_project"

    return "canvas_assignment"


# ----------------------------------------------------
# HOURS ESTIMATOR (your exact rules)
# ----------------------------------------------------
def estimate_hours(title: str, due):
    t = title.lower()

    if t.startswith("cp "):
        return 0.7

    if "survey" in t:
        return 0.25

    if "notebook" in t:
        return 1.0

    if "quiz" in t:
        return 1.0

    if "homework" in t or " hw" in t or t.startswith("hw "):
        return 2.5

    if "lab" in t:
        return 2.0

    if "proposal" in t:
        return 3.0

    if "project" in t:
        return 4.0

    if "exam" in t or "midterm" in t or "final" in t:
        return 5.0

    return 2.0  # fallback


# ----------------------------------------------------
# ICS PARSER — FULLY FIXED
# ----------------------------------------------------
def parse_ics(text: str):
    cal = Calendar(text)
    events = []

    for e in cal.events:
        start = normalize_dt(e.begin)
        end   = normalize_dt(e.end)

        ev = Event(
            id=str(uuid.uuid4()),
            title=e.name,
            start_time=start,
            end_time=end,
            location=e.location or "",
            type=classify_event(e.name),
            priority=1
        )
        events.append(ev)

    return events


# ----------------------------------------------------
# EXTRACT CANVAS TASKS
# ----------------------------------------------------
ASSIGNMENT_TYPES = {
    "homework", "quiz", "exam", "draft", "notebook",
    "proposal", "team_project", "prelab", "lab", "survey",
    "quick_task", "canvas_assignment",
}


def extract_canvas_tasks_from_ics(text: str):
    events = parse_ics(text)
    tasks = []

    for e in events:
        if e.type not in ASSIGNMENT_TYPES:
            continue

        # Parse due into real datetime
        raw = e.end_time
        dt = datetime.datetime.fromisoformat(raw)

        # Apply timezone removal if needed
        if dt.tzinfo:
            dt = dt.replace(tzinfo=None)

        tasks.append({
            "name": e.title,
            "due": dt.isoformat(),
            "hours": estimate_hours(e.title, dt),
        })

    return tasks


# ----------------------------------------------------
# FILTER TASKS FOR THIS WEEK
# ----------------------------------------------------
def extract_canvas_tasks_for_this_week(canvas_ics_text: str):
    all_tasks = extract_canvas_tasks_from_ics(canvas_ics_text)

    if not all_tasks:
        return []

    today = datetime.date.today()
    week_end = today + datetime.timedelta(days=7)

    weekly = []
    for t in all_tasks:
        dt = datetime.datetime.fromisoformat(t["due"])
        due_date = dt.date()

        if today <= due_date <= week_end:
            weekly.append(t)

    weekly.sort(key=lambda x: x["due"])
    return weekly
