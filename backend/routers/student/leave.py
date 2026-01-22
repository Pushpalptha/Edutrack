from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models import StudentLeaveRequest, User
from schemas import StudentLeaveRequestCreate, StudentLeaveRequestSchema
from auth_utils import get_current_active_user
import datetime

router = APIRouter(tags=["Student Leave"])

@router.post("/apply", response_model=StudentLeaveRequestSchema)
def apply_leave(
    leave_data: StudentLeaveRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    if current_user.role.lower() != "student":
        raise HTTPException(status_code=403, detail="Only students can apply for leave here")
    
    new_leave = StudentLeaveRequest(
        user_id=current_user.id,
        student_id=leave_data.student_id,
        start_date=leave_data.start_date,
        end_date=leave_data.end_date,
        reason=leave_data.reason,
        leave_type=leave_data.leave_type,
        status="pending",
        created_at=datetime.datetime.utcnow()
    )
    
    db.add(new_leave)
    db.commit()
    db.refresh(new_leave)
    return new_leave

@router.get("/history", response_model=List[StudentLeaveRequestSchema])
def get_leave_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    if current_user.role.lower() != "student":
        raise HTTPException(status_code=403, detail="Only students can access their leave history")
        
    return db.query(StudentLeaveRequest).filter(StudentLeaveRequest.user_id == current_user.id).all()
