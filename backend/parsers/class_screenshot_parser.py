import pytesseract
from PIL import Image
import re
import uuid
from datetime import datetime
from models.events import Event

BASE = {
    "M": "2025-01-06",
    "T": "2025-01-07",
    "W": "2025-01-08",
    "R": "2025-01-09",
    "F": "2025-01-10",
}

# Regex matches lines like:
# "COMS 4240-01 ... TR 11:00 AM - 1:00 PM 0449 CARVER"
pattern = re.compile(
    r"([A-Z]{3,4}\s*\d{3,4}[A-Z]?)"          # Course code
    r".*?(M|T|W|R|F|MWF|MW|TR)"              # Days
    r".*?(\d{1,2}:\d{2}\s*[AP]M)"            # Start
    r"\s*-\s*"
    r"(\d{1,2}:\d{2}\s*[AP]M)"               # End
    r".*?(\d{3,5}.*)"                        # Location starts with number
)

def parse_class_screenshot(path: str):
    text = pytesseract.image_to_string(Image.open(path))

    events = []

    for match in pattern.finditer(text):
        code, days, start, end, location = match.groups()

        start_24 = datetime.strptime(start, "%I:%M %p").strftime("%H:%M")
        end_24   = datetime.strptime(end, "%I:%M %p").strftime("%H:%M")

        for d in days:
            if d not in BASE:
                continue

            start_dt = f"{BASE[d]}T{start_24}"
            end_dt   = f"{BASE[d]}T{end_24}"

            events.append(Event(
                id=str(uuid.uuid4()),
                title=code,
                start_time=start_dt,
                end_time=end_dt,
                location=location.strip(),
                type="class",
                priority=2
            ))

    return events
