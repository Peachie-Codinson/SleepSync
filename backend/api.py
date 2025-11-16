from fastapi import FastAPI, File, UploadFile, Form
from fastapi.responses import JSONResponse
import tempfile
from pathlib import Path

from ingest.all_parsers import ingest_all
from preprocess.build_problem import build_problem
from solver.ortools_solver import solve
from preprocess.exporter import schedule_to_weekly_grid

app = FastAPI()

@app.post("/api/upload")
async def upload_files(excel: UploadFile = File(None),
                       canvas: UploadFile = File(None)):
    temp = tempfile.gettempdir()

    excel_path = None
    canvas_text = None

    if excel:
        excel_path = Path(temp) / excel.filename
        with open(excel_path, "wb") as f:
            f.write(await excel.read())

    if canvas:
        ics_path = Path(temp) / canvas.filename
        with open(ics_path, "wb") as f:
            f.write(await canvas.read())
        canvas_text = ics_path.read_text(errors="ignore")

    # INGEST EVENTS
    events = ingest_all({
        "excel": str(excel_path) if excel_path else None,
        "ics_class": canvas_text,
        "ics_general": None,
        "screenshot": None,
    })

    # CANVAS TASKS
    tasks = []
    for e in events:
        # Event is a Pydantic object
        if hasattr(e, "source") and e.source == "canvas":
            tasks.append({
                "name": e.name,
                "due": e.end,
                "hours": estimate_hours(e.name, e.end)
            })

    # CLASS SCHEDULE (EXCEL)
    classes = []
    for e in events:
        if hasattr(e, "category") and e.category == "class":
            classes.append({
                "name": e.name,
                "start": e.start,
                "end": e.end,
                "day": e.day
            })

    return {
        "events": [e.model_dump() for e in events],  # send dictionaries to frontend
        "tasks": tasks,
        "classes": classes
    }


@app.post("/api/schedule")
async def generate_schedule(
    excel_file: UploadFile = File(...),
    ics_file: UploadFile = File(...),

    hw1_hours: int = Form(...),
    exam_hours: int = Form(...),
    project_hours: int = Form(...),

    sleep_start: int = Form(...),
    sleep_end: int = Form(...),

    max_block: int = Form(...),
    commute_buffer: int = Form(...),
):
    # Save files to temp folder
    temp_dir = Path(tempfile.mkdtemp())
    excel_path = temp_dir / "schedule.xlsx"
    ics_path = temp_dir / "calendar.ics"

    excel_path.write_bytes(await excel_file.read())
    ics_path.write_bytes(await ics_file.read())

    # Prepare inputs for parser
    def read_text(p):
        return p.read_text(encoding="utf-8", errors="ignore")

    inputs = {
        "excel": str(excel_path),
        "ics_class": read_text(ics_path),
        "ics_general": None,
        "screenshot": None
    }

    events = ingest_all(inputs)

    # Build tasks
    tasks = [
        {"name": "HW1", "hours": hw1_hours},
        {"name": "Exam Study", "hours": exam_hours},
        {"name": "Project", "hours": project_hours},
    ]

    user = {
        "sleep_start": sleep_start,
        "sleep_end": sleep_end,
        "max_block": max_block,
        "commute_buffer": commute_buffer
    }

    problem = build_problem(events, tasks, user)
    schedule = solve(problem)

    if schedule is None:
        return JSONResponse({"error": "No feasible schedule"}, status_code=400)

    grid = schedule_to_weekly_grid(schedule)
    return grid
