# app.py
import streamlit as st
import pandas as pd
import json
from datetime import datetime
from pathlib import Path

# ---------- BACKEND ----------
from ingest.all_parsers import ingest_all
from preprocess.build_problem import build_problem
from solver.ortools_solver import solve
from preprocess.exporter import schedule_to_weekly_grid
from preprocess.ics_task_estimator import estimate_task_hours_from_ics
from preprocess.excel_schedule_parser import parse_excel_schedule
# -----------------------------

st.set_page_config(page_title="Smart Study Scheduler", layout="wide")
st.title("Smart Study Scheduler")

# -------------------------------------------------
# 1. FILE UPLOAD
# -------------------------------------------------
col1, col2 = st.columns(2)
with col1:
    excel_file = st.file_uploader("Upload Course Schedule (Excel)", type=["xlsx"])
with col2:
    ics_file = st.file_uploader("Upload Canvas Calendar (ICS)", type=["ics"])

# -------------------------------------------------
# 2. AUTO-ESTIMATE TASKS FROM ICS
# -------------------------------------------------
estimated_tasks = []
if ics_file:
    with st.spinner("Estimating tasks from Canvas..."):
        ics_text = ics_file.getvalue().decode("utf-8", errors="ignore")
        inputs = {"ics_general": ics_text}
        events = ingest_all(inputs)
        estimated_tasks = estimate_task_hours_from_ics(events, datetime.now())

    if estimated_tasks:
        st.success(f"Found {len(estimated_tasks)} tasks due this week!")
        df = pd.DataFrame(estimated_tasks)
        st.dataframe(df[["name", "hours", "due"]], use_container_width=True)
    else:
        st.warning("No Canvas assignments due this week.")

# -------------------------------------------------
# 3. MANUAL TASK ENTRY (optional override)
# -------------------------------------------------
st.subheader("Manual Task Entry (optional)")
manual_input = st.text_area(
    "Add/edit tasks: `Task Name | Hours` (one per line)",
    height=100,
    placeholder="HW1 | 3\nProject | 4"
)

# -------------------------------------------------
# 4. COMBINE TASKS
# -------------------------------------------------
final_tasks = []
for t in estimated_tasks:
    final_tasks.append({"name": t["name"], "hours": t["hours"] * 0.7})  # low-ball 70%

if manual_input.strip():
    for line in manual_input.strip().splitlines():
        if "|" not in line:
            continue
        name, hrs = line.split("|", 1)
        try:
            hrs = float(hrs.strip())
            final_tasks.append({"name": name.strip(), "hours": hrs * 0.7})
        except:
            st.warning(f"Invalid: {line}")

if final_tasks:
    st.write("**Final low-balled tasks used by scheduler:**")
    st.table([{"Task": t["name"], "Hours": f"{t['hours']:.1f}"} for t in final_tasks])

# -------------------------------------------------
# 5. USER SETTINGS
# -------------------------------------------------
st.subheader("Preferences")
sleep_start = st.slider("Sleep Start", 0, 1439, 60, step=30, format="%02d:%02d")
sleep_end = st.slider("Sleep End", 0, 1439, 480, step=30, format="%02d:%02d")
max_block = st.slider("Max Study Block (min)", 60, 180, 120, step=15)
commute_buffer = st.slider("Commute Buffer (min)", 0, 30, 10, step=5)

# -------------------------------------------------
# 6. RUN SCHEDULER
# -------------------------------------------------
if st.button("Generate Smart Schedule", type="primary"):
    if not excel_file or not ics_file:
        st.error("Please upload both files.")
    elif not final_tasks:
        st.error("No tasks to schedule.")
    else:
        with st.spinner("Parsing..."):
            inputs = {
                "excel": excel_file,
                "ics_general": ics_file.getvalue().decode("utf-8", errors="ignore")
            }
            all_events = ingest_all(inputs)
            class_events = parse_excel_schedule(excel_file)

        user = {
            "sleep_start": sleep_start,
            "sleep_end": sleep_end,
            "max_block": max_block,
            "commute_buffer": commute_buffer
        }

        with st.spinner("Building problem..."):
            problem = build_problem(all_events, final_tasks, user)

        with st.spinner("Solving..."):
            schedule = solve(problem)

        if not schedule:
            st.error("No feasible schedule. Try reducing hours.")
        else:
            output = schedule_to_weekly_grid(schedule)

            # ------------------- OVERLAY CLASS SCHEDULE -------------------
            st.subheader("Weekly Schedule (Classes + Study)")
            days = ["Mon","Tue","Wed","Thu","Fri","Sat","Sun"]
            grid = {d: [""] * 48 for d in days}  # 30-min slots

            # Add study blocks
            for item in schedule:
                day = days[item["day"]]
                start_slot = item["start"] // 30
                end_slot = item["end"] // 30
                label = f"Study: {item['task']}"
                for s in range(start_slot, end_slot):
                    if s < 48:
                        grid[day][s] = label

            # Add class schedule
            for ev in class_events:
                day = days[ev["day"]]
                start_slot = ev["start"] // 30
                end_slot = ev["end"] // 30
                label = f"Class: {ev['task']}"
                for s in range(start_slot, end_slot):
                    if s < 48:
                        if grid[day][s]:
                            grid[day][s] += f" | {label}"
                        else:
                            grid[day][s] = label

            # Display
            index = [f"{h:02d}:00" for h in range(24)] + [f"{h:02d}:30" for h in range(24)]
            df_grid = pd.DataFrame(grid, index=index[:48])
            st.dataframe(
                df_grid.style.applymap(
                    lambda x: "background-color: #ffcccc" if x and "Class" in x else
                              "background-color: #ccffcc" if x and "Study" in x else
                              ""
                ),
                height=800
            )

            # Legend
            st.markdown("**Legend:** <span style='background:#ffcccc;padding:2px'>Class</span> | <span style='background:#ccffcc;padding:2px'>Study</span>", unsafe_allow_html=True)

            # Export
            st.download_button("Download JSON", json.dumps(output, indent=2), "schedule.json", "application/json")