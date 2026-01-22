from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from database import get_db
from models import User, Notification, Assignment, AttendanceRecord
from auth_utils import get_current_active_user
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/student/dashboard", tags=["Student Dashboard"])

class DashboardSummary(BaseModel):
    name: str
    attendance: str
    gpa: str
    credits: str
    notices: List[dict]

@router.get("/summary", response_model=DashboardSummary)
def get_dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    # 1. Fetch Notices (Recent Notifications)
    notices = db.query(Notification).filter(
        Notification.user_id == current_user.id
    ).order_by(Notification.created_at.desc()).limit(5).all()
    
    formatted_notices = [
        {"id": n.id, "title": n.title, "desc": n.message}
        for n in notices
    ]

    # 2. Add some default mock notices if none found
    if not formatted_notices:
        formatted_notices = [
            {"id": 1, "title": "Annual Sports Meet", "desc": "Registrations open until Friday."},
            {"id": 2, "title": "Holiday Update", "desc": "School remains closed on Monday."}
        ]

    # 3. Dynamic Stats (Mocking GPA and Credits for now as requested, could be dynamic later)
    # Attendance logic (Example: placeholder 94%)
    attendance_val = "94%"
    
    # GPA logic (Example: placeholder 3.8)
    gpa_val = "3.8"
    
    # Credits logic (Example: placeholder 32/40)
    credits_val = "32/40"

    return {
        "name": current_user.name,
        "attendance": attendance_val,
        "gpa": gpa_val,
        "credits": credits_val,
        "notices": formatted_notices
    }
