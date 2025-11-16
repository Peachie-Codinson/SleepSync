def minutes_to_hhmm(m):
    h = m // 60
    mm = m % 60
    return f"{h:02d}:{mm:02d}"

def schedule_to_weekly_grid(schedule):
    days = ["Monday","Tuesday","Wednesday","Thursday","Friday","Saturday","Sunday"]
    grid = {d: [] for d in days}

    for entry in schedule:
        d = days[entry["day"]]

        grid[d].append({
            "title": entry["task"],
            "start": minutes_to_hhmm(entry["start"]),
            "end": minutes_to_hhmm(entry["end"]),
            "type": "study"   # or "class" if adding events later
        })

    # Sort each column by time
    for d in days:
        grid[d].sort(key=lambda x: x["start"])

    return {"weekly_grid": grid}
