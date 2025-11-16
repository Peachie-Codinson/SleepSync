from preprocess.build_problem import build_problem
from solver.ortools_solver import solve
from models.events import Event
from datetime import datetime

def dt(day, h, m):
    base = ["2025-01-06","2025-01-07","2025-01-08","2025-01-09","2025-01-10","2025-01-11","2025-01-12"]
    return f"{base[day]}T{h:02d}:{m:02d}"

events = [
    Event(id="1", title="CS 311 Lecture",
          start_time=dt(0,10,0), end_time=dt(0,11,0),
          location="", type="class", priority=2),
    Event(id="2", title="Work",
          start_time=dt(1,14,0), end_time=dt(1,17,0),
          location="", type="work", priority=2),
]

tasks = [
    {"name": "HW1", "hours": 3},
    {"name": "Exam Study", "hours": 5}
]

user = {
    "sleep_start": 60,
    "sleep_end": 480,
    "max_block": 120,
    "commute_buffer": 10
}

problem = build_problem(events, tasks, user)
timeline = solve(problem)

print("\n=== GENERATED SCHEDULE ===")
for item in timeline:
    print(item)
