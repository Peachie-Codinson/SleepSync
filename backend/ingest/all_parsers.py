from parsers import (
    class_excel_parser,
    class_screenshot_parser,
    ics_parser,
    class_ics_parser,
)

def ingest_all(inputs):
    """
    inputs = {
        "excel": "path.xlsx" or None,
        "ics_class": "text" or None,
        "ics_general": "text" or None,
        "screenshot": "path.png" or None,
    }
    """

    events = []

    if inputs.get("excel"):
        events.extend(class_excel_parser.parse_class_excel(inputs["excel"]))

    if inputs.get("ics_class"):
        events.extend(class_ics_parser.parse_class_ics(inputs["ics_class"]))

    if inputs.get("ics_general"):
        events.extend(ics_parser.parse_ics(inputs["ics_general"]))

    if inputs.get("screenshot"):
        events.extend(class_screenshot_parser.parse_class_screenshot(inputs["screenshot"]))

    return events