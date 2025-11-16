from ics import Calendar
import uuid
from models.events import Event

def parse_ics(text: str):
    cal = Calendar(text)
    events = []

    for e in cal.events:

        # Detect all-day event safely
        if hasattr(e, "all_day") and e.all_day:
            start = e.begin.date().isoformat()
            end = start
        else:
            start = e.begin.datetime.isoformat()
            end = e.end.datetime.isoformat()

        title = e.name or ""

        # 🟢 classify Canvas events
        evt_type = classify_event(title)

        ev = Event(
            id=str(uuid.uuid4()),
            title=title,
            start_time=start,
            end_time=end,
            location=e.location or "",
            type=evt_type,   # ← use classifier instead of "class"/"event"
            priority=1,
        )

        events.append(ev)

    return events


def classify_event(title: str) -> str:
    t = title.lower()

    if "exam" in t:
        return "exam"
    
    if "survey" in t:
        return "survey"
    if "quiz" in t:
        return "quiz"
    if "homework" in t or "hw" in t:
        return "homework"
    if "draft" in t:
        return "draft"
    if "prelab" in t:
        return "prelab"
    if "lab" in t:
        return "lab"
    if "team" in t:
        return "team_project"
    if "proposal" in t:
        return "proposal"
    if "final" in t:
        return "major_deadline"

    return "canvas_assignment"
