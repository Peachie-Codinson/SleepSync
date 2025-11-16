# preprocess/event_adapter.py
from datetime import datetime
from typing import List, Dict

DAY_MINUTES = 1440


def _clamp(v: int, lo: int, hi: int) -> int:
    """Clamp value to [lo, hi] inclusive."""
    return max(lo, min(hi, v))


def convert_events_to_forbidden(events: List[object], commute_buffer: int = 0) -> List[Dict]:
    """
    Convert calendar events (either parsed objects or raw dicts) into
    a list of *forbidden* intervals.

    Each entry in the output:
        {
            "day":   int,               # 0-6 (Mon-Sun)
            "start": int,               # minutes after midnight, may be <0
            "end":   int,               # minutes after midnight, may be >1440
            "wraps": bool               # True only for the *sleep* block that crosses midnight
        }
    """
    forbidden = []

    for ev in events:
        # --------------------------------------------------------------
        # 1. Already-parsed objects (your parser gives .day, .start_min, .end_min)
        # --------------------------------------------------------------
        if hasattr(ev, "day") and hasattr(ev, "start_min"):
            start = getattr(ev, "start_min") - commute_buffer
            end   = getattr(ev, "end_min")   + commute_buffer
            forbidden.append({
                "day":   getattr(ev, "day"),
                "start": start,
                "end":   end,
                "wraps": False
            })
            continue

        # --------------------------------------------------------------
        # 2. Raw dict / JSON with ISO strings
        # --------------------------------------------------------------
        try:
            start_dt = datetime.fromisoformat(ev["start_time"] if isinstance(ev, dict) else ev.start_time)
            end_dt   = datetime.fromisoformat(ev["end_time"]   if isinstance(ev, dict) else ev.end_time)
        except Exception:
            # skip malformed entries silently
            continue

        day   = start_dt.weekday()
        start = start_dt.hour * 60 + start_dt.minute - commute_buffer
        end   = end_dt.hour   * 60 + end_dt.minute   + commute_buffer

        forbidden.append({
            "day":   day,
            "start": start,
            "end":   end,
            "wraps": False
        })

    return forbidden


def compute_free_slots(forbidden: List[Dict], days: int = 7) -> List[Dict]:
    """
    Given a list of *forbidden* intervals (possibly with negative start /
    end > 1440), return the **free** gaps per day.

    Output format matches the solver:
        [{"day": int, "start": int, "end": int}, ...]
    """
    slots = []

    for d in range(days):
        # -----------------------------------------------------------------
        # Collect all intervals that intersect day *d* (including wraps)
        # -----------------------------------------------------------------
        intervals = []                     # list of (start, end) in *absolute* minutes
        for f in forbidden:
            f_day   = f["day"]
            f_start = f_day * DAY_MINUTES + f["start"]
            f_end   = f_day * DAY_MINUTES + f["end"]

            # Normal interval
            if not f.get("wraps"):
                intervals.append((f_start, f_end))
                continue

            # ----------- WRAPPING SLEEP (e.g. 22:00-06:00) -----------------
            # It occupies:
            #   * from f_day   *1440 + start  → (f_day+1)*1440
            #   * from f_day+1 *1440          → f_day+1 *1440 + end
            # We only keep the part that touches day *d*.
            if f_day == d:                         # tail of previous night's sleep
                intervals.append((f_day * DAY_MINUTES + f["start"], (f_day + 1) * DAY_MINUTES))
            if (f_day + 1) % days == d:            # head of next day's sleep
                intervals.append(((f_day + 1) * DAY_MINUTES, (f_day + 1) * DAY_MINUTES + f["end"]))

        # -----------------------------------------------------------------
        # Merge overlapping intervals on this day
        # -----------------------------------------------------------------
        if not intervals:
            slots.append({"day": d, "start": 0, "end": DAY_MINUTES})
            continue

        intervals.sort()
        merged = []
        cur_s, cur_e = intervals[0]
        for s, e in intervals[1:]:
            if s <= cur_e:
                cur_e = max(cur_e, e)
            else:
                merged.append((cur_s, cur_e))
                cur_s, cur_e = s, e
        merged.append((cur_s, cur_e))

        # -----------------------------------------------------------------
        # Convert merged absolute intervals → free gaps
        # -----------------------------------------------------------------
        day_start = d * DAY_MINUTES
        day_end   = (d + 1) * DAY_MINUTES
        cur = day_start

        for s, e in merged:
            s = _clamp(s, day_start, day_end)
            e = _clamp(e, day_start, day_end)
            if cur < s:
                slots.append({"day": d, "start": cur - day_start, "end": s - day_start})
            cur = max(cur, e)

        if cur < day_end:
            slots.append({"day": d, "start": cur - day_start, "end": day_end - day_start})

    return slots