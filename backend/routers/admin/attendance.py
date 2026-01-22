from typing import List
from datetime import date, datetime
import io
import base64
try:
    import qrcode
except ImportError:
    qrcode = None
from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from database import get_db
from models import AttendanceRecord, Student, ClassSession, User, UserRole
from auth_utils import get_current_active_user
from services import attendance_service

router = APIRouter(prefix="/admin/attendance", tags=["Admin Attendance"])

@router.post("/mark")
async def mark_attendance(
    session_id: int,
    records: List[dict] = Body(..., example=[{"student_id": 1, "status": "present"}]),
    db_session: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    Bulk mark attendance for a class session.
    """
    if current_user.role not in [UserRole.ADMIN, UserRole.TEACHER]:
        raise HTTPException(status_code=403, detail="Not authorized")
    
    # Check if session exists
    class_session = db_session.get(ClassSession, session_id)
    if not class_session:
        raise HTTPException(status_code=404, detail="Class Session not found")

    created_records = []
    for record in records:
        sid = record.get("student_id")
        status = record.get("status")
        
        # Check if already exists
        existing = db_session.query(AttendanceRecord).filter(
            AttendanceRecord.session_id == session_id,
            AttendanceRecord.student_id == sid
        ).first()
        
        if existing:
            existing.status = status
            existing.timestamp = datetime.utcnow()
            db_session.add(existing)
            created_records.append(existing)
        else:
            new_record = AttendanceRecord(
                session_id=session_id,
                student_id=sid,
                status=status
            )
            db_session.add(new_record)
            created_records.append(new_record)
            
    try:
        db_session.commit()
    except Exception as e:
        db_session.rollback()
        # Check for integrity error (foreign key)
        if "foreign key constraint" in str(e).lower():
            raise HTTPException(status_code=400, detail="Invalid student_id: Student does not exist.")
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

    # Refetch to return full objects
    return created_records

@router.post("/start-session")
async def start_session(
    body: dict = Body(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    # Mocking session creation
    return {"session_id": "SESS-" + datetime.now().strftime("%Y%m%d%H%M%S")}

@router.post("/scan")
async def scan_attendance_event(
    body: dict = Body(...),
    db: Session = Depends(get_db)
):
    # Mocking scan event
    return {"status": "present", "message": "Attendance scanned"}

@router.post("/end-session")
async def end_session(
    body: dict = Body(...),
    db: Session = Depends(get_db)
):
    return {"message": "Session ended"}

@router.post("/notify")
async def notify_absentees(
    body: dict = Body(...),
    db: Session = Depends(get_db)
):
    return {"status": "success", "message": "Notifications queued"}

@router.get("/live-status")
async def get_live_status(
    db: Session = Depends(get_db)
):
    return attendance_service.get_live_school_status(db)

@router.get("/analytics/subjects")
async def get_subject_stats(
    db: Session = Depends(get_db)
):
    return attendance_service.get_subject_performance(db)

@router.get("/analytics/alerts")
async def get_alerts(
    db: Session = Depends(get_db)
):
    return attendance_service.get_dashboard_alerts(db)

@router.get("/history/subject/{subject_name}")
async def get_subject_history_api(
    subject_name: str,
    db: Session = Depends(get_db)
):
    return attendance_service.get_subject_history(db, subject_name)

@router.post("/generate-qr")
async def generate_qr_route(body: dict = Body(...), db: Session = Depends(get_db)):
    student_id = body.get("student_id", "UNKNOWN")
    print(f"DEBUG: Generating QR for Student ID: {student_id}")
    qr_base64 = attendance_service.generate_student_qr(student_id, db)

    return {
        "student_id": student_id,
        "qr_code": qr_base64
    }

@router.get("/report/daily/{date_str}")
async def get_daily_attendance_report(
    date_str: str,
    db: Session = Depends(get_db)
):
    # Parse date
    try:
        target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except:
        raise HTTPException(status_code=400, detail="Invalid date format")
    
    return {"date": date_str, "status": "Ready for download"}
