# -------------------------------------------------------
# Test script to validate Canvas task extraction
# -------------------------------------------------------

from pathlib import Path
from utils.canvas_tasks import extract_canvas_tasks_from_ics, extract_canvas_tasks_for_this_week


def test_canvas_tasks():
    # CHANGE THIS TO ANY FILE YOU WANT TO TEST
    ICS_FILE = r"C:\Users\buinh\Downloads\test.ics"

    ics_path = Path(ICS_FILE)
    if not ics_path.exists():
        print("❌ ICS file not found:", ICS_FILE)
        return

    # Read file text
    print("📄 Reading:", ICS_FILE)
    canvas_text = ics_path.read_text(encoding="utf-8", errors="ignore")

    # Extract tasks
    tasks = extract_canvas_tasks_for_this_week(canvas_text)

    print("\n✅ Extracted Canvas Tasks:")
    for t in tasks:
        print(f" - {t['name']} | due: {t['due']} | hours: {t['hours']}")

    print("\nRaw object:")
    print(tasks)


# -------------------------------------------------------
# Run test directly
# -------------------------------------------------------
if __name__ == "__main__":
    test_canvas_tasks()
