# build_problem.py
from preprocess.event_adapter import convert_events_to_forbidden, compute_free_slots
from preprocess.task_adapter import convert_tasks_to_blocks

def build_problem(events, tasks, user):
    DAYS = 7
    DAY_MIN = 1440

    # -------------------------------------------------------------------
    # 1. Calendar events → forbidden windows (commute buffer applied)
    # -------------------------------------------------------------------
    forbidden = convert_events_to_forbidden(
        events,
        commute_buffer=user.get("commute_buffer", 0)
    )

    # -------------------------------------------------------------------
    # 2. Sleep – ONE block per day, possibly wrapping midnight
    # -------------------------------------------------------------------
    sleep_start = user["sleep_start"]      # e.g. 22*60 = 1320
    sleep_end   = user["sleep_end"]        # e.g. 6*60  = 360

    for d in range(DAYS):
        if sleep_start < sleep_end:
            # fully inside one day
            forbidden.append({
                "day":   d,
                "start": sleep_start,
                "end":   sleep_end,
                "wraps": False
            })
        else:
            # wraps → store as a *single* long interval that the solver will split
            forbidden.append({
                "day":   d,
                "start": sleep_start,
                "end":   sleep_end + DAY_MIN,
                "wraps": True
            })

    # -------------------------------------------------------------------
    # 3. Compute *free* time slots (the missing piece!)
    # -------------------------------------------------------------------
    timeslots = compute_free_slots(forbidden, days=DAYS)

    # -------------------------------------------------------------------
    # 4. Study blocks
    # -------------------------------------------------------------------
    study_blocks = convert_tasks_to_blocks(tasks)
    for b in study_blocks:
        b.update({
            "must_schedule": True,
            "type": "study",
            "location": None,
            "min_gap": 90
        })

    # -------------------------------------------------------------------
    # 5. Optional gym blocks
    # -------------------------------------------------------------------
    gym_blocks = []
    if user.get("gym_hours"):
        for i in range(user["gym_hours"]["times_per_week"]):
            gym_blocks.append({
                "id": f"gym_{i}",
                "duration": user["gym_hours"]["duration"],
                "task": "Gym",
                "type": "gym",
                "must_schedule": True,
                "min_gap": 0,
                "location": None,
            })

    # -------------------------------------------------------------------
    # 6. Optional daily lunch (soft)
    # -------------------------------------------------------------------
    lunch_blocks = []
    if user.get("lunch_duration"):
        for d in range(DAYS):
            lunch_blocks.append({
                "id": f"lunch_{d}",
                "duration": user["lunch_duration"],
                "task": "Lunch",
                "type": "lunch",
                "must_schedule": False,
                "min_gap": 0,
                "location": None,
            })

    # -------------------------------------------------------------------
    # 7. Merge everything the solver expects
    # -------------------------------------------------------------------
    all_blocks = study_blocks + gym_blocks + lunch_blocks

    return {
        "timeslots": timeslots,
        "study_blocks": all_blocks,
        "forbidden": forbidden,
        "user": {
            "sleep_start": user["sleep_start"],
            "sleep_end": user["sleep_end"],
            "max_block": user.get("max_block_len", 120),  # default to 2 hours if missing
            "commute_buffer": user.get("commute_buffer", 0),
        }
    }
