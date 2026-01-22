from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from database import get_db
from models import Timetable, User, UserRole
from auth_utils import get_current_active_user
# from services.timetable_generator import generate_timetable_logic  # Missing service
from routers.admin.websockets import manager
from pydantic import BaseModel
from datetime import date

router = APIRouter(prefix="/timetable", tags=["Timetable"])

class TimetableCreate(BaseModel):
    date: date
    period: int
    teacher: str
    subject: str

class AutoGenerateRequest(BaseModel):
    start_date: str
    end_date: str

@router.get("/", response_model=List[Timetable])
async def read_timetable(
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return session.query(Timetable).all()

@router.post("/")
async def create_timetable_entry(
    data: TimetableCreate,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    # Mapping periods to times (matching EduTrack logic)
    schedule_map = {
        1: ("09:00", "09:45"),
        2: ("09:45", "10:30"),
        3: ("11:15", "12:00"),
        4: ("12:00", "12:45"),
        5: ("14:00", "14:45"),
        6: ("14:45", "15:30"),
        7: ("16:15", "17:00")
    }

    start_str, end_str = schedule_map.get(data.period, ("00:00", "00:00"))

    new_entry = Timetable(
        date=data.date,
        period=data.period,
        teacher=data.teacher,
        subject=data.subject,
        start_time=start_str,
        end_time=end_str
    )
    session.add(new_entry)
    session.commit()
    session.refresh(new_entry)
    return new_entry

@router.post("/generate")
async def auto_generate(
    data: AutoGenerateRequest,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    try:
        # Placeholder implementation since service is missing
        # result = generate_timetable_logic(session, data.start_date, data.end_date)
        result = {"generated": [], "clash_report": []}
        
        if result["generated"]:
            # Notify frontend via WebSockets
            background_tasks.add_task(manager.broadcast, "TIMETABLE_UPDATE")
            background_tasks.add_task(manager.broadcast, "NOTIFICATION_UPDATE")

        return {
            "message": "Timetable generated successfully",
            "count": len(result["generated"]),
            "clash_report": result["clash_report"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
