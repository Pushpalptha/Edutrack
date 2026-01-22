from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models import StudentLeaveRequest, User
from schemas import StudentLeaveRequestCreate, StudentLeaveRequestSchema
from auth_utils import get_current_active_user
import datetime

router = APIRouter(tags=["Parent Leave"])

@router.post("/apply", response_model=StudentLeaveRequestSchema)
def apply_leave_for_student(
    leave_data: StudentLeaveRequestCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    if current_user.role.lower() != "parent":
        raise HTTPException(status_code=403, detail="Only parents can apply for leave for their children")
    
    # Ideally, we should verify that this student_id belongs to one of the parent's children.
    # For now, we will follow the pattern of other parent endpoints which assume children mapping is handled by IDs.
    
    new_leave = StudentLeaveRequest(
        user_id=current_user.id, # Parent's user ID is stored as the requester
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

@router.get("/status/{student_id}", response_model=List[StudentLeaveRequestSchema])
def get_student_leave_status(
    student_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    if current_user.role.lower() != "parent":
        raise HTTPException(status_code=403, detail="Only parents can view child's leave status")
        
    return db.query(StudentLeaveRequest).filter(StudentLeaveRequest.student_id == student_id).all()
