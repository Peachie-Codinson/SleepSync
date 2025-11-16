import uuid
import pandas as pd
from datetime import datetime
from models.events import Event

BASE = {
    "M": "2025-01-06",
    "T": "2025-01-07",
    "W": "2025-01-08",
    "R": "2025-01-09",
    "F": "2025-01-10",
}

def parse_class_excel(path: str):
    # Load sheet (the real one is the FIRST sheet in your file)
    df = pd.read_excel(path, header=None)

    # B3 is header → row index 2 in pandas
    header_row = df.iloc[2]

    # Assign headers and drop first 3 rows
    df = df.iloc[3:].copy()
    df.columns = header_row

    # Clean column name formatting
    df = df.rename(columns=lambda s: str(s).strip())

    # Required fields
    COURSE_COL = "Course Listing"
    MEET_COL = "Meeting Patterns"

    # Remove rows without course info
    df = df[df[COURSE_COL].notna() & df[MEET_COL].notna()]

    events = []

    for _, row in df.iterrows():
        course = str(row[COURSE_COL]).strip()
        meeting = str(row[MEET_COL]).strip()

        # Example:
        # "MWF | 12:05 PM - 12:55 PM | 0005 PHYSICS - Physics Hall"
        parts = [p.strip() for p in meeting.split("|")]

        if len(parts) < 3:
            continue

        days = parts[0]        # MWF
        times = parts[1]       # 12:05 PM - 12:55 PM
        location = parts[2]    # 0005 PHYSICS - Physics Hall

        # Extract start/end times
        start_str, end_str = [t.strip() for t in times.split("-")]

        start_24 = datetime.strptime(start_str, "%I:%M %p").strftime("%H:%M")
        end_24   = datetime.strptime(end_str, "%I:%M %p").strftime("%H:%M")

        # Emit an event for each day character (M,W,F)
        for d in days:
            if d not in BASE:
                continue

            start_dt = f"{BASE[d]}T{start_24}"
            end_dt   = f"{BASE[d]}T{end_24}"

            events.append(Event(
                id=str(uuid.uuid4()),
                title=course,
                start_time=start_dt,
                end_time=end_dt,
                location=location,
                type="class",
                priority=2
            ))

    return events
