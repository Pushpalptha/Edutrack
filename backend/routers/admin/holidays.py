from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Holiday, User, UserRole
from auth_utils import get_current_active_user
from pydantic import BaseModel

router = APIRouter(prefix="/holidays", tags=["Holidays"])

class HolidayCreate(BaseModel):
    name: str
    date: str
    description: Optional[str] = None

@router.get("/")
async def read_holidays(
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    holidays = session.query(Holiday).all()
    
    # Convert to frontend format
    return [
        {
            "id": h.id,
            "title": h.name,
            "date": h.date,
            "notes": h.description,
            "type": "Full Day"
        }
        for h in holidays
    ]

@router.post("/")
async def create_holiday(
    data: dict, 
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    new_holiday = Holiday(
        name=data["name"],
        date=data["date"],
        description=data.get("description", "")
    )
    session.add(new_holiday)
    session.commit()
    session.refresh(new_holiday)
    
    return {
        "id": new_holiday.id,
        "title": new_holiday.name,
        "date": new_holiday.date,
        "notes": new_holiday.description,
        "type": "Full Day"
    }

@router.put("/{holiday_id}")
async def update_holiday(
    holiday_id: int,
    data: dict,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    holiday = session.query(Holiday).filter(Holiday.id == holiday_id).first()
    if not holiday:
        raise HTTPException(status_code=404, detail="Holiday not found")
    
    holiday.name = data.get("name", holiday.name)
    holiday.date = data.get("date", holiday.date)
    holiday.description = data.get("description", holiday.description)
    
    session.add(holiday)
    session.commit()
    session.refresh(holiday)
    
    return holiday

@router.delete("/{holiday_id}")
async def delete_holiday(
    holiday_id: int,
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    holiday = session.query(Holiday).filter(Holiday.id == holiday_id).first()
    if not holiday:
        raise HTTPException(status_code=404, detail="Holiday not found")
    
    session.delete(holiday)
    session.commit()
    return {"message": "Holiday deleted"}
