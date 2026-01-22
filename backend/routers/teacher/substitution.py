from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from datetime import datetime
from pydantic import BaseModel

from services.ai_substitution import suggest_substitute
from database import get_db
from models import LeaveRequest, SubstitutionLog, SubstitutionNotification, User
from schemas import LeaveRequestCreate, LeaveRequestSchema, SubstitutionLogSchema, SubstitutionNotificationSchema

from utils.notifications import notify_role, create_notification

router = APIRouter()

@router.post("/leave", response_model=LeaveRequestSchema)
async def create_leave_request(data: LeaveRequestCreate, db: Session = Depends(get_db)):
    print(f"DEBUG: Received leave request for teacher_id={data.teacher_id}")
    # 1. Verify teacher exists
    teacher = db.query(User).filter(User.id == data.teacher_id, User.role.ilike("teacher")).first()
    if not teacher:
        raise HTTPException(status_code=422, detail=f"Teacher with ID {data.teacher_id} not found")

    # 2. Create leave record
    new_request = LeaveRequest(
        teacher_id=data.teacher_id,
        leave_date=data.leave_date,
        reason=data.reason,
        status="pending", 
        created_at=datetime.now().isoformat()
    )
    db.add(new_request)
    db.commit()
    db.refresh(new_request)
    
    # 3. Notify Admin (NEW)
    await notify_role(
        db=db,
        role="admin",
        title="Teacher Leave Request",
        message=f"Teacher {teacher.name} has requested leave for {data.leave_date}.",
        notification_type="alert"
    )

    # 4. Notify Teacher (Confirmation)
    await create_notification(
        db=db,
        user_id=teacher.id,
        title="Leave Request Submitted",
        message=f"Your leave request for {data.leave_date} has been submitted and is awaiting approval.",
        notification_type="info"
    )

    return new_request

class StatusUpdate(BaseModel):
    status: str

@router.put("/leave/{request_id}/status", response_model=LeaveRequestSchema)
def update_leave_status(request_id: int, update: StatusUpdate, db: Session = Depends(get_db)):
    leave_req = db.query(LeaveRequest).filter(LeaveRequest.id == request_id).first()
    if not leave_req:
        raise HTTPException(status_code=404, detail="Leave request not found")

    old_status = leave_req.status
    new_status = update.status.lower()
    leave_req.status = new_status

    # Logic when status changes to Approved
    if new_status == "approved" and old_status != "approved":
        # 1. Create Substitution Log (AI Logic)
        sub_id, sub_reason = suggest_substitute(db, leave_req)

        # Parse date correctly
        leave_dt = datetime.fromisoformat(leave_req.leave_date) if "T" in leave_req.leave_date else datetime.strptime(leave_req.leave_date, "%Y-%m-%d")
        
        if sub_id:
            new_log = SubstitutionLog(
                original_teacher_id=leave_req.teacher_id,
                substitute_teacher_id=sub_id,
                date=leave_dt,
                period=1,
                reason=f"AI: {sub_reason}", 
                created_at=datetime.now()
            )
            db.add(new_log)
        
        # 2. Notification
        new_notif = SubstitutionNotification(
            recipient_email="teacher@school.com", # In real app, fetch teacher email
            message=f"Leave Approved for {leave_req.leave_date}. Substitution assigned to Teacher {sub_id} ({sub_reason}).",
            created_at=datetime.now().isoformat()
        )
        db.add(new_notif)

    elif new_status == "rejected":
         new_notif = SubstitutionNotification(
            recipient_email="teacher@school.com",
            message=f"Leave Request for {leave_req.leave_date} was rejected.",
            created_at=datetime.now().isoformat()
        )
         db.add(new_notif)

    db.commit()
    db.refresh(leave_req)
    db.commit()
    db.refresh(leave_req)
    return leave_req

class AssignSubstitute(BaseModel):
    substitute_teacher_id: int

@router.put("/leave/{request_id}/assign-substitute", response_model=LeaveRequestSchema)
def assign_substitute(request_id: int, data: AssignSubstitute, db: Session = Depends(get_db)):
    # 1. Fetch Leave
    leave_req = db.query(LeaveRequest).filter(LeaveRequest.id == request_id).first()
    if not leave_req:
        raise HTTPException(status_code=404, detail="Leave request not found")

    # 2. Update Status to Approved
    if leave_req.status != "approved":
        leave_req.status = "approved"

    # 3. Find or Create Substitution Log
    # Parse date correctly
    leave_dt = datetime.fromisoformat(leave_req.leave_date) if "T" in leave_req.leave_date else datetime.strptime(leave_req.leave_date, "%Y-%m-%d")

    log = db.query(SubstitutionLog).filter(
        SubstitutionLog.original_teacher_id == leave_req.teacher_id,
        SubstitutionLog.date == leave_dt
    ).first()

    if log:
        log.substitute_teacher_id = data.substitute_teacher_id
    else:
        new_log = SubstitutionLog(
            original_teacher_id=leave_req.teacher_id,
            substitute_teacher_id=data.substitute_teacher_id,
            date=leave_dt,
            period=1,
            reason=leave_req.reason,
            created_at=datetime.now()
        )
        db.add(new_log)

    # 4. Notification
    new_notif = SubstitutionNotification(
        recipient_email="teacher@school.com", 
        message=f"You have been assigned as a substitute for Teacher {leave_req.teacher_id} on {leave_req.leave_date}.",
        created_at=datetime.now().isoformat()
    )
    db.add(new_notif)

    db.commit()
    db.refresh(leave_req)
    return leave_req

    db.commit()
    db.refresh(leave_req)
    return leave_req

@router.get("/leave/{request_id}/suggest")
def suggest_substitution_endpoint(request_id: int, db: Session = Depends(get_db)):
    leave_req = db.query(LeaveRequest).filter(LeaveRequest.id == request_id).first()
    if not leave_req:
        raise HTTPException(status_code=404, detail="Leave request not found")

    sub_id, reason = suggest_substitute(db, leave_req)
    return { "suggested_id": sub_id, "reason": reason }

@router.get("/leave", response_model=List[LeaveRequestSchema])
def get_leave_requests(db: Session = Depends(get_db)):
    return db.query(LeaveRequest).order_by(LeaveRequest.id.desc()).all()

@router.get("/logs", response_model=List[SubstitutionLogSchema])
def get_substitution_logs(db: Session = Depends(get_db)):
    return db.query(SubstitutionLog).order_by(SubstitutionLog.id.desc()).all()

@router.get("/notifications", response_model=List[SubstitutionNotificationSchema])
def get_substitution_notifications(db: Session = Depends(get_db)):
    return db.query(SubstitutionNotification).order_by(SubstitutionNotification.id.desc()).all()
