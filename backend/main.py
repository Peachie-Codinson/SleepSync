from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import uvicorn
import tempfile
from pathlib import Path
import datetime

from ingest.all_parsers import ingest_all
from preprocess.build_problem import build_problem
from solver.ortools_solver import solve
from preprocess.exporter import schedule_to_weekly_grid

# NEW – final corrected parser
from utils.canvas_tasks import extract_canvas_tasks_from_ics, estimate_hours, extract_canvas_tasks_for_this_week


# ---------------------------------------------------------------------
# FASTAPI SETUP
# ---------------------------------------------------------------------
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------
# /api/upload   —  UPLOAD PARSERS (EXCEL + ICS)
# ---------------------------------------------------------------------
@app.post("/api/upload")
async def upload_files(excel: UploadFile = File(None),
                       canvas: UploadFile = File(None)):

    temp = Path(tempfile.gettempdir())

    excel_path = None
    ics_class_text = None
    ics_general_text = None

    # Excel file (class schedule)
    if excel:
        excel_path = temp / excel.filename
        excel_path.write_bytes(await excel.read())

    # ICS file (Canvas general)
    if canvas:
        ics_general_path = temp / canvas.filename
        ics_general_path.write_bytes(await canvas.read())
        ics_general_text = ics_general_path.read_text(errors="ignore")

    # --------------------------------------------
    # STEP 1: Parse class schedule (Excel + optional ICS class)
    # --------------------------------------------
    events = ingest_all({
        "excel": str(excel_path) if excel_path else None,
        "ics_class": None,          # DO NOT feed Canvas ICS here
        "ics_general": None,
        "screenshot": None,
    })

    # Convert real class events
    classes = []
    for e in events:
        if getattr(e, "category", "") == "class":
            start = datetime.datetime.fromisoformat(e.start)
            end   = datetime.datetime.fromisoformat(e.end)

            classes.append({
                "name": e.name,
                "day": start.weekday(),
                "start": start.hour * 60 + start.minute,
                "end": end.hour * 60 + end.minute
            })

    # --------------------------------------------
    # STEP 2: Parse CANVAS TASKS from ICS GENERAL
    # --------------------------------------------
    tasks = []
    if ics_general_text:
        tasks = extract_canvas_tasks_for_this_week(ics_general_text)

    # --------------------------------------------
    # RETURN CLEAN DATA
    # --------------------------------------------
    return {
        "events": [e.model_dump() for e in events],  # only real class events
        "tasks": tasks,                               # canvas deadlines
        "classes": classes
    }


# ---------------------------------------------------------------------
# /api/solve — Convert payload → OR-Tools → weekly grid
# ---------------------------------------------------------------------
@app.post("/api/solve")
async def solve_schedule(payload: dict):

    events = payload["events"]
    tasks = payload["tasks"]
    user = payload["user"]

    # Ensure numeric fields
    user["sleep_start"] = int(user["sleep_start"])
    user["sleep_end"] = int(user["sleep_end"])
    user["max_block_len"] = int(user["max_block_len"])
    user["commute_buffer"] = int(user["commute_buffer"])

    # Build & solve
    problem = build_problem(events, tasks, user)
    schedule = solve(problem)

    if not schedule:
        return {"schedule": []}

    return {
        "schedule": schedule,
        "grid": schedule_to_weekly_grid(schedule),
    }


# ---------------------------------------------------------------------
# SERVER ENTRY
# ---------------------------------------------------------------------
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
