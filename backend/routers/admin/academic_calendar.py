from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Holiday, Timetable, AcademicSettings as AcademicSettingsModel
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/api/v1/academic-calendar", tags=["Admin Academic Calendar"])

# --- FESTIVALS (Mock Google Calendar) ---

@router.get("/festivals")
async def get_festivals():
    """Mock endpoint to simulate fetching festivals from Google Calendar"""
    return [
        {"date": "2025-01-01", "name": "New Year's Day (2025)"},
        {"date": "2025-12-25", "name": "Christmas (2025)"},
        {"date": "2026-01-01", "name": "New Year's Day"},
        {"date": "2026-01-14", "name": "Makar Sankranti"},
        {"date": "2026-01-26", "name": "Republic Day"},
        {"date": "2026-03-14", "name": "Holi"},
        {"date": "2026-03-31", "name": "Eid ul-Fitr"},
        {"date": "2026-04-10", "name": "Ram Navami"},
        {"date": "2026-04-18", "name": "Good Friday"},
        {"date": "2026-08-15", "name": "Independence Day"},
        {"date": "2026-08-16", "name": "Janmashtami"},
        {"date": "2026-09-05", "name": "Ganesh Chaturthi"},
        {"date": "2026-10-02", "name": "Gandhi Jayanti"},
        {"date": "2026-10-20", "name": "Diwali"},
        {"date": "2026-12-25", "name": "Christmas"},
    ]

# --- SCHEDULE SETTINGS ---

class ScheduleSettingsCreate(BaseModel):
    start_time: str
    end_time: str
    slot_duration: int

@router.get("/settings")
async def get_schedule_settings(
    db: Session = Depends(get_db)
):
    """Get current schedule settings"""
    try:
        settings = db.query(ScheduleSettingsModel).first()
        if not settings:
            # Return default settings
            return {
                "start_time": "09:00",
                "end_time": "16:00",
                "slot_duration": 45
            }
        return {
            "start_time": settings.start_time,
            "end_time": settings.end_time,
            "slot_duration": settings.slot_duration
        }
    except Exception as e:
        print(f"Error in get_schedule_settings: {e}")
        return {
            "start_time": "09:00",
            "end_time": "16:00",
            "slot_duration": 45
        }

@router.post("/settings")
async def update_schedule_settings(
    data: ScheduleSettingsCreate,
    db: Session = Depends(get_db)
):
    """Update schedule settings"""
    try:
        settings = db.query(AcademicSettingsModel).first()
        if settings:
            settings.start_time = data.start_time
            settings.end_time = data.end_time
            settings.slot_duration = data.slot_duration
        else:
            settings = AcademicSettingsModel(
                start_time=data.start_time,
                end_time=data.end_time,
                slot_duration=data.slot_duration
            )
        
        db.add(settings)
        db.commit()
        db.refresh(settings)
        
        return {
            "status": "success",
            "start_time": settings.start_time,
            "end_time": settings.end_time,
            "slot_duration": settings.slot_duration
        }
    except Exception as e:
        print(f"Error in update_schedule_settings: {e}")
        raise HTTPException(status_code=500, detail=f"Error saving settings: {str(e)}")

# --- HOLIDAYS (re-exposed under academic calendar namespace) ---

class HolidayCreate(BaseModel):
    date: str
    name: str
    description: Optional[str] = None

@router.get("/holidays")
async def get_holidays(
    db: Session = Depends(get_db)
):
    """Get all holidays, including virtual Google festivals"""
    try:
        # Fetch from DB
        db_holidays = db.query(Holiday).all()
        formatted_holidays = [
            {
                "id": f"db-{h.id}",
                "date": h.date,
                "title": h.name,
                "notes": h.description,
                "type": "Full Day"
            }
            for h in db_holidays
        ]
        
        # Inject Google Festivals
        festivals = await get_festivals()
        for f in festivals:
            # Avoid duplicates if they were manually added to DB
            if not any(h["date"] == f["date"] and h["title"] == f["name"] for h in formatted_holidays):
                formatted_holidays.append({
                    "id": f"fest-{f['date']}",
                    "date": f["date"],
                    "title": f["name"],
                    "notes": "Synced from Google Calendar",
                    "type": "Festival"
                })
        
        return formatted_holidays
    except Exception as e:
        print(f"Error in get_holidays: {e}")
        # Fallback to just festivals if DB fails
        return [
            {
                "id": f"fest-{f['date']}",
                "date": f['date'],
                "title": f['name'],
                "notes": "Synced from Google Calendar",
                "type": "Festival"
            }
            for f in await get_festivals()
        ]

@router.post("/holidays")
async def create_holiday(
    data: HolidayCreate,
    db: Session = Depends(get_db)
):
    """Create a new holiday"""
    try:
        print(f"Creating holiday: {data.name} on {data.date}")
        
        new_holiday = Holiday(
            date=data.date,
            name=data.name,
            description=data.description or ""
        )
        db.add(new_holiday)
        db.commit()
        db.refresh(new_holiday)
        
        return {
            "id": new_holiday.id,
            "date": new_holiday.date,
            "title": new_holiday.name,
            "notes": new_holiday.description,
            "type": "Full Day"
        }
    except Exception as e:
        print(f"Error in create_holiday: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating holiday: {str(e)}")

@router.put("/holidays/{holiday_id}")
async def update_holiday(
    holiday_id: int,
    data: HolidayCreate,
    db: Session = Depends(get_db)
):
    """Update a holiday"""
    try:
        holiday = db.query(Holiday).filter(Holiday.id == holiday_id).first()
        if not holiday:
            raise HTTPException(status_code=404, detail="Holiday not found")
        
        holiday.date = data.date
        holiday.name = data.name
        holiday.description = data.description
        
        db.add(holiday)
        db.commit()
        db.refresh(holiday)
        
        return {
            "id": holiday.id,
            "date": holiday.date,
            "title": holiday.name,
            "notes": holiday.description,
            "type": "Full Day"
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in update_holiday: {e}")
        raise HTTPException(status_code=500, detail=f"Error updating holiday: {str(e)}")

@router.delete("/holidays/{holiday_id}")
async def delete_holiday(
    holiday_id: int,
    db: Session = Depends(get_db)
):
    """Delete a holiday"""
    try:
        holiday = db.query(Holiday).filter(Holiday.id == holiday_id).first()
        if not holiday:
            raise HTTPException(status_code=404, detail="Holiday not found")
        
        db.delete(holiday)
        db.commit()
        
        return {"status": "success", "message": "Holiday deleted"}
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in delete_holiday: {e}")
        raise HTTPException(status_code=500, detail=f"Error deleting holiday: {str(e)}")

# --- TIMETABLE (re-exposed under academic calendar namespace) ---

class TimetableCreate(BaseModel):
    date: str
    period: int
    teacher: str
    subject: str
    start_time: Optional[str] = None
    end_time: Optional[str] = None

@router.get("/timetable")
async def get_timetable(
    db: Session = Depends(get_db)
):
    """Get all timetable entries"""
    try:
        entries = db.query(Timetable).all()
        return [
            {
                "id": e.id,
                "date": e.date.isoformat() if isinstance(e.date, datetime) else e.date,
                "period": e.period,
                "start_time": e.start_time,
                "end_time": e.end_time,
                "teacher": e.teacher,
                "subject": e.subject
            }
            for e in entries
        ]
    except Exception as e:
        print(f"Error in get_timetable: {e}")
        return []

@router.post("/timetable")
async def create_timetable_entry(
    data: TimetableCreate,
    db: Session = Depends(get_db)
):
    """Create a new timetable entry"""
    try:
        # Default Period to time mapping if not provided
        schedule_map = {
            1: ("09:00", "09:45"),
            2: ("09:45", "10:30"),
            3: ("10:45", "11:30"),
            4: ("11:30", "12:15"),
            5: ("12:15", "13:00"),
            6: ("14:00", "14:45"),
            7: ("14:45", "15:30"),
            8: ("15:45", "16:30"),
        }
        
        default_start, default_end = schedule_map.get(data.period, ("09:00", "09:45"))
        start_time = data.start_time or default_start
        end_time = data.end_time or default_end
        
        # Parse date more reliably for both ISO and short date formats
        try:
            if "T" in data.date:
                date_obj = datetime.fromisoformat(data.date.split("T")[0])
            else:
                date_obj = datetime.strptime(data.date, "%Y-%m-%d")
        except:
            date_obj = datetime.fromisoformat(data.date) if isinstance(data.date, str) else data.date

        new_entry = Timetable(
            date=date_obj,
            period=data.period,
            teacher=data.teacher,
            subject=data.subject,
            start_time=start_time,
            end_time=end_time
        )
        db.add(new_entry)
        db.commit()
        db.refresh(new_entry)
        
        print(f"Successfully created timetable entry: {new_entry.id}")
        
        return {
            "id": new_entry.id,
            "date": new_entry.date.isoformat(),
            "period": new_entry.period,
            "start_time": new_entry.start_time,
            "end_time": new_entry.end_time,
            "teacher": new_entry.teacher,
            "subject": new_entry.subject
        }
    except Exception as e:
        print(f"Error in create_timetable_entry: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Error creating timetable entry: {str(e)}")

@router.put("/timetable/{entry_id}")
async def update_timetable_entry(
    entry_id: int,
    data: TimetableCreate,
    db: Session = Depends(get_db)
):
    """Update a timetable entry"""
    try:
        entry = db.query(Timetable).filter(Timetable.id == entry_id).first()
        if not entry:
            raise HTTPException(status_code=404, detail="Timetable entry not found")
        
        schedule_map = {
            1: ("09:00", "09:45"),
            2: ("09:45", "10:30"),
            3: ("10:45", "11:30"),
            4: ("11:30", "12:15"),
            5: ("12:15", "13:00"),
            6: ("14:00", "14:45"),
            7: ("14:45", "15:30"),
            8: ("15:45", "16:30"),
        }
        
        start_time, end_time = schedule_map.get(data.period, ("09:00", "09:45"))
        date_obj = datetime.fromisoformat(data.date) if isinstance(data.date, str) else data.date
        
        entry.date = date_obj
        entry.period = data.period
        entry.teacher = data.teacher
        entry.subject = data.subject
        entry.start_time = start_time
        entry.end_time = end_time
        
        db.add(entry)
        db.commit()
        db.refresh(entry)
        
        return {
            "id": entry.id,
            "date": entry.date.isoformat(),
            "period": entry.period,
            "start_time": entry.start_time,
            "end_time": entry.end_time,
            "teacher": entry.teacher,
            "subject": entry.subject
        }
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in update_timetable_entry: {e}")
        raise HTTPException(status_code=500, detail=f"Error updating timetable entry: {str(e)}")

@router.delete("/timetable/{entry_id}")
async def delete_timetable_entry(
    entry_id: int,
    db: Session = Depends(get_db)
):
    """Delete a timetable entry"""
    try:
        entry = db.query(Timetable).filter(Timetable.id == entry_id).first()
        if not entry:
            raise HTTPException(status_code=404, detail="Timetable entry not found")
        
        db.delete(entry)
        db.commit()
        
        return {"status": "success", "message": "Timetable entry deleted"}
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in delete_timetable_entry: {e}")
        raise HTTPException(status_code=500, detail=f"Error deleting timetable entry: {str(e)}")
