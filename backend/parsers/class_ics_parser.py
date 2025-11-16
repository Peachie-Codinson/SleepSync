from ics import Calendar
import uuid
from models.events import Event

def parse_class_ics(text: str):
    cal = Calendar(text)
    events = []

    for e in cal.events:
        ev = Event(
            id=str(uuid.uuid4()),
            title=e.name,
            start_time=e.begin.datetime.isoformat(),
            end_time=e.end.datetime.isoformat(),
            location=e.location or "",
            type="class",
            priority=2
        )
        events.append(ev)

    return events
