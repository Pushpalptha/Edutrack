from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from database import get_db, engine
from models import Teacher, TeacherLeave, Timetable, SubstitutionLog, Notification, User
from auth_utils import get_current_active_user
from services.ai_substitution import find_best_substitute
from routers.admin.websockets import manager
from pydantic import BaseModel
from datetime import date, datetime
import asyncio

router = APIRouter(prefix="/admin/substitution", tags=["Admin Substitution"])

class LeaveRequest(BaseModel):
    teacher_id: int
    leave_date: date
    reason: Optional[str] = None

def send_email_notification(to_email: str, subject: str, body: str):
    print(f"--- [MOCK EMAIL] To: {to_email} | Subject: {subject} ---\n{body}\n-----------------------")

async def process_substitution(teacher_id: int, leave_date: date):
    with Session(engine) as db:
        original_teacher = db.query(Teacher).filter(Teacher.id == teacher_id).first()
        if not original_teacher:
            return

        # Get name from profile or user
        teacher_name = original_teacher.full_name
        if not teacher_name and original_teacher.user:
            teacher_name = original_teacher.user.name

        if not teacher_name:
            teacher_name = f"Teacher {teacher_id}"

        # Fetch classes by teacher NAME
        classes = db.query(Timetable).filter(
            Timetable.date == datetime.combine(leave_date, datetime.min.time()),
            Timetable.teacher == teacher_name
        ).all()

        for cls in classes:
            all_teachers = db.query(Teacher).all()
            
            busy_names = set(r[0] for r in db.query(Timetable.teacher).filter(
                Timetable.date == datetime.combine(leave_date, datetime.min.time()),
                Timetable.period == cls.period
            ).all())
            
            leave_ids = set(r[0] for r in db.query(TeacherLeave.teacher_id).filter(
                TeacherLeave.leave_date == datetime.combine(leave_date, datetime.min.time())
            ).all())
            
            candidates = []
            for t in all_teachers:
                t_name = t.full_name or (t.user.name if t.user else f"Teacher {t.id}")
                if t_name not in busy_names and t.id not in leave_ids:
                    candidates.append({
                        "id": t.id,
                        "name": t_name,
                        "subjects_taught": t.subject_specialization
                    })
            
            if not candidates:
                continue

            best_sub_id, ai_reason = find_best_substitute(cls.subject, candidates)
            best_sub = db.query(Teacher).filter(Teacher.id == best_sub_id).first()
            
            if best_sub:
                best_sub_name = best_sub.full_name or (best_sub.user.name if best_sub.user else f"Teacher {best_sub_id}")
                cls.teacher = best_sub_name
                
                log = SubstitutionLog(
                    original_teacher_id=teacher_id,
                    substitute_teacher_id=best_sub.id,
                    date=datetime.combine(leave_date, datetime.min.time()),
                    period=cls.period,
                    reason=ai_reason
                )
                db.add(log)
                
                if best_sub.user:
                    message_text = f"You have been assigned a substitution class: Period {cls.period}, {cls.subject} (Date: {leave_date})"
                    note = Notification(
                        user_id=best_sub.user.id,
                        title="Substitution Assigned",
                        message=message_text,
                        type="alert"
                    )
                    db.add(note)
                    send_email_notification(best_sub.user.email, "Substitution Assigned", message_text)
                
        db.commit()
        await manager.broadcast("NOTIFICATION_UPDATE")

@router.post("/leave")
async def report_leave(
    request: LeaveRequest, 
    background_tasks: BackgroundTasks, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    leave = TeacherLeave(
        teacher_id=request.teacher_id,
        leave_date=datetime.combine(request.leave_date, datetime.min.time()),
        reason=request.reason
    )
    db.add(leave)
    db.commit()
    
    # Trigger background substitution process
    background_tasks.add_task(process_substitution, request.teacher_id, request.leave_date)
    
    return {"message": "Leave recorded and substitution process started."}

@router.get("/leave", response_model=List[dict])
async def get_leaves(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    leaves = db.query(TeacherLeave).all()
    return [{"id": l.id, "teacher_id": l.teacher_id, "leave_date": l.leave_date.isoformat(), "reason": l.reason, "status": l.status} for l in leaves]

@router.get("/logs", response_model=List[dict])
async def get_substitution_logs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    logs = db.query(SubstitutionLog).all()
    return [{
        "id": l.id,
        "original_teacher_id": l.original_teacher_id,
        "substitute_teacher_id": l.substitute_teacher_id,
        "date": l.date.isoformat(),
        "period": l.period,
        "reason": l.reason
    } for l in logs]

@router.get("/notifications", response_model=List[dict])
async def get_notifications(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    # Only return notifications for the current user
    results = db.query(Notification).filter(Notification.user_id == current_user.id).order_by(Notification.created_at.desc()).all()
    return [{
        "id": n.id,
        "user_id": n.user_id,
        "title": n.title,
        "message": n.message,
        "type": n.type,
        "is_read": n.is_read,
        "created_at": n.created_at.isoformat()
    } for n in results]
