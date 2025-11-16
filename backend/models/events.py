from pydantic import BaseModel

class Event(BaseModel):
    id: str
    title: str
    start_time: str               # ISO string
    end_time: str | None = None   # allow missing or same-day
    location: str = ""
    type: str = "event"
    priority: int = 1
