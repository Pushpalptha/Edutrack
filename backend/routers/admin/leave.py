from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models import StudentLeaveRequest, User
from schemas import StudentLeaveRequestSchema
from auth_utils import get_current_active_user
from pydantic import BaseModel

router = APIRouter(prefix="/admin/leave", tags=["Admin Leave Management"])

class LeaveStatusUpdate(BaseModel):
    status: str # approved, rejected, pending

@router.get("/requests", response_model=List[StudentLeaveRequestSchema])
def get_all_leave_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    if current_user.role.lower() != "admin":
        raise HTTPException(status_code=403, detail="Only admins can access all leave requests")
        
    return db.query(StudentLeaveRequest).all()

@router.put("/requests/{request_id}/status", response_model=StudentLeaveRequestSchema)
def update_leave_status(
    request_id: int,
    status_update: LeaveStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    if current_user.role.lower() != "admin":
        raise HTTPException(status_code=403, detail="Only admins can update leave status")
    
    leave_req = db.query(StudentLeaveRequest).filter(StudentLeaveRequest.id == request_id).first()
    if not leave_req:
        raise HTTPException(status_code=404, detail="Leave request not found")
    
    leave_req.status = status_update.status.lower()
    db.commit()
    db.refresh(leave_req)
    return leave_req
