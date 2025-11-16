# preprocess/excel_schedule_parser.py
import pandas as pd
from datetime import datetime, timedelta

WEEK_START = 0  # Monday = 0

def parse_excel_schedule(excel_file) -> list:
    """
    Parse Excel class schedule → list of events with day, start, end (minutes)
    """
    df = pd.read_excel(excel_file)
    events = []

    # Expected columns: Day, Start Time, End Time, Course
    day_map = {"Mon": 0, "Tue": 1, "Wed": 2, "Thu": 3, "Fri": 4, "Sat": 5, "Sun": 6}
    
    for _, row in df.iterrows():
        day_str = str(row.get("Day", "")).strip()
        if day_str not in day_map:
            continue
        day = day_map[day_str]

        start_str = str(row.get("Start Time", "") or row.get("Time", ""))
        end_str = str(row.get("End Time", "") or start_str)

        try:
            start_min = _time_to_min(start_str)
            end_min = _time_to_min(end_str)
            if end_min <= start_min:
                end_min = start_min + 60
        except:
            continue

        events.append({
            "day": day,
            "start": start_min,
            "end": end_min,
            "task": str(row.get("Course", "Class"))
        })

    return events

def _time_to_min(t):
    t = str(t).strip().upper()
    if "AM" in t or "PM" in t:
        return int(datetime.strptime(t, "%I:%M %p").strftime("%H%M"))
    else:
        return int(datetime.strptime(t, "%H:%M").strftime("%H%M"))