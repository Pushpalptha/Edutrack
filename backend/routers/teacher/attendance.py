from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
import schemas
import models
from database import get_db
from datetime import datetime

router = APIRouter(
    tags=["attendance"]
)

@router.post("/attendance/")
def create_attendance_bulk(attendance_list: List[schemas.AttendanceCreate], db: Session = Depends(get_db)):
    created_records = []
    for item in attendance_list:
        db_attendance = models.AttendanceModel(
            student_id=int(item.student_id) if item.student_id.isdigit() else 0,
            class_name=item.class_name,
            section=item.section,
            date=item.date,
            time=item.time,
            status=item.status
        )
        db.add(db_attendance)
        created_records.append(db_attendance)
    db.commit()
    for r in created_records:
        db.refresh(r)
    return created_records

@router.get("/attendance/", response_model=List[schemas.Attendance])
def read_attendance(class_name: str, section: str, date: str, db: Session = Depends(get_db)):
    return db.query(models.AttendanceModel).filter(
        models.AttendanceModel.class_name == class_name,
        models.AttendanceModel.section == section,
        models.AttendanceModel.date == date
    ).all()

@router.post("/attendance/start-session")
def start_session(data: schemas.AttendanceSessionStart):
    return {"session_id": f"SES-{data.class_id}-{data.subject_id}"}

@router.post("/attendance/scan")
def scan_student(data: schemas.AttendanceScan, db: Session = Depends(get_db)):
    student = db.query(models.StudentModel).filter(models.StudentModel.roll_no == data.student_id).first()
    
    if not student and data.student_id.isdigit():
        student = db.query(models.StudentModel).filter(models.StudentModel.id == int(data.student_id)).first()
        
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    today = datetime.now().strftime("%Y-%m-%d")
    current_time = datetime.now().strftime("%H:%M")

    attendance = db.query(models.AttendanceModel).filter(
        models.AttendanceModel.student_id == student.id,
        models.AttendanceModel.date == today
    ).first()

    if attendance:
        if attendance.status == "present":
            attendance.out_time = current_time
        else:
            attendance.status = "present"
            if not attendance.time:
                attendance.time = current_time
    else:
        attendance = models.AttendanceModel(
            student_id=student.id,
            class_name=student.class_name,
            section=student.section,
            date=today,
            time=current_time,
            status="present"
        )
        db.add(attendance)
    
    db.commit()
    db.refresh(attendance)
    
    return {
        "status": "success", 
        "data": {
            "id": str(student.roll_no),
            "name": student.name,
            "status": attendance.status,
            "timestamp": attendance.time,
            "out_time": attendance.out_time
        }
    }

@router.post("/attendance/mark")
async def mark_attendance(data: schemas.AttendanceMark, db: Session = Depends(get_db)):
    student = db.query(models.StudentModel).filter(models.StudentModel.roll_no == data.student_id).first()
    if not student and data.student_id.isdigit():
        student = db.query(models.StudentModel).filter(models.StudentModel.id == int(data.student_id)).first()
        
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    today = datetime.now().strftime("%Y-%m-%d")
    current_time = datetime.now().strftime("%H:%M")

    attendance = db.query(models.AttendanceModel).filter(
        models.AttendanceModel.student_id == student.id,
        models.AttendanceModel.date == today
    ).first()

    if attendance:
        attendance.status = data.status
        attendance.time = current_time 
    else:
        attendance = models.AttendanceModel(
            student_id=student.id,
            class_name=student.class_name,
            section=student.section,
            date=today,
            time=current_time,
            status=data.status
        )
        db.add(attendance)
    
    db.commit()
    db.refresh(attendance)

    # --- NOTIFICATION LOGIC ---
    try:
        from utils.notifications import create_notification
        from models import User
        # Find user record for this student
        user = db.query(User).filter(User.student_id == student.roll_no).first()
        if user:
            await create_notification(
                db=db,
                user_id=user.id,
                title="Attendance Marked",
                message=f"You have been marked {data.status} for today ({today}).",
                notification_type="info"
            )
    except Exception as e:
        print(f"Failed to send attendance notification: {e}")
    
    return {
        "status": "success",
        "data": {
            "id": str(student.roll_no),
            "name": student.name,
            "status": attendance.status,
            "timestamp": attendance.time
        }
    }


@router.post("/attendance/end-session")
def end_session(data: schemas.AttendanceEnd):
    return {"status": "session_ended"}

@router.post("/attendance/notify")
def notify_parents(data: schemas.AttendanceNotify):
    return {"status": "notifications_sent"}
