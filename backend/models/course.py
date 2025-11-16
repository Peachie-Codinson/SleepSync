from pydantic import BaseModel
from typing import List, Dict, Any

class Meeting(BaseModel):
    day: str
    start: str
    end: str
    location: str

class Assignment(BaseModel):
    title: str
    due: str
    type: str
    relative_weight: float = 0
    estimated_hours: float = 0
    raw: Dict[str, Any] = {}

class Course(BaseModel):
    code: str
    title: str
    meetings: List[Meeting]
    assignments: List[Assignment]
    weekly_required_hours: float = 0
