from pydantic import BaseModel
from typing import Optional, List

class CalendarSettingsSchema(BaseModel):
    start_time: str
    end_time: str
    slot_duration: int

class HolidaySchema(BaseModel):
    date: str
    name: str
    description: Optional[str] = ""
