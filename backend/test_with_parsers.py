from ingest.all_parsers import ingest_all
from preprocess.build_problem import build_problem
from solver.ortools_solver import solve
from preprocess.exporter import schedule_to_weekly_grid
import json

from pathlib import Path

# ==== 1. LOAD YOUR REAL FILES ====
# Put test files anywhere and adjust paths here:

excel_path = r"C:\Users\buinh\Downloads\View_My_Courses.xlsx"
ics_class_path = r"C:\Users\buinh\Downloads\test.ics"
ics_general_path = r"C:\Users\buinh\Desktop\google_calendar.ics"
screenshot_path = r"C:\Users\buinh\Desktop\class_screenshot.png"

# Read ICS as text safely
def read_text_if_exists(path):
    if path and Path(path).exists():
        return Path(path).read_text(encoding="utf-8", errors="ignore")
    return None

inputs = {
    "excel": excel_path if Path(excel_path).exists() else None,
    "ics_class": read_text_if_exists(ics_class_path),
    "ics_general": read_text_if_exists(ics_general_path),
    "screenshot": screenshot_path if Path(screenshot_path).exists() else None,
}

print("=== Loading Events ===")
events = ingest_all(inputs)
print(f"Parsed {len(events)} events from your files.")

# ==== 2. Define some test tasks ====
tasks = [
    {"name": "HW1", "hours": 3},
    {"name": "Exam Study", "hours": 5},
    {"name": "Project", "hours": 4}
]

# ==== 3. Define user constraints ====
user = {
    "sleep_start": 60,   # 1:00 AM
    "sleep_end": 480,    # 8:00 AM
    "max_block": 120,    # max 2h continuous study
    "commute_buffer": 10 # 10 min before/after each event
}

# ==== 4. Build problem ====
problem = build_problem(events, tasks, user)



# print("\n=== DEBUG: EVENTS (forbidden intervals) ===")
# for f in problem["forbidden"][:20]:
#     print(f)

# print("\n=== DEBUG: FREE GAPS (slots) ===")
# for g in problem["timeslots"][:20]:
#     print(g)

# print("\nTotal forbidden:", len(problem["forbidden"]))
# print("Total free gaps:", len(problem["timeslots"]))

# ==== 5. Solve ====
schedule = solve(problem)

# ==== 6. Print results ====
if schedule is None:
    print("No feasible schedule found.")
else: 
    output = schedule_to_weekly_grid(schedule)

    print(json.dumps(output, indent=2))

    # Also print human-readable
    print("\n=== FINAL WEEK SCHEDULE ===")
    days = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
    for item in schedule:
        print(f"{days[item['day']]} {item['start']:04d} → {item['end']:04d} | {item['task']}")
