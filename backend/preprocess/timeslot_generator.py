from datetime import datetime

def generate_dynamic_slots(events, sleep_start, sleep_end):
    DAY_MIN = 7*60     # 07:00
    DAY_MAX = 23*60    # 23:00

    # Collect all blocked intervals per day
    busy = {d: [] for d in range(7)}

    for ev in events:
        try:
            start = datetime.fromisoformat(ev.start_time)
            end = datetime.fromisoformat(ev.end_time)
        except:
            continue

        d = start.weekday()
        s = start.hour*60 + start.minute
        e = end.hour*60 + end.minute

        # Clamp to day bounds
        s = max(s, DAY_MIN)
        e = min(e, DAY_MAX)
        if e > s:
            busy[d].append((s, e))

    # Add sleep block to each day
    for d in range(7):
        busy[d].append((sleep_start, sleep_end))

    # Compute free gaps
    free = []
    for d in range(7):
        blocks = sorted(busy[d])
        cur = DAY_MIN
        for (s, e) in blocks:
            if cur < s:
                free.append({"day": d, "start": cur, "end": s})
            cur = max(cur, e)
        if cur < DAY_MAX:
            free.append({"day": d, "start": cur, "end": DAY_MAX})

    return free
