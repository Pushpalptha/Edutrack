from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models import Notification, User
from schemas import NotificationSchema
import datetime

router = APIRouter(
    prefix="/notifications",
    tags=["Notifications"],
    responses={404: {"description": "Not found"}},
)

# -----------------------------
# GET NOTIFICATIONS
# -----------------------------
@router.get("/{user_id}", response_model=List[NotificationSchema])
def get_user_notifications(user_id: str, db: Session = Depends(get_db)):
    """
    Fetch notifications for a specific user.
    user_id can be the primary key ID or student_id/teacher_id string.
    We'll try to resolve it to the User table ID.
    """
    from sqlalchemy import or_
    
    # 1. Resolve user
    user_filter = (
        (User.student_id == user_id) |
        (User.teacher_id == user_id) |
        (User.email == user_id) |
        (User.name == user_id)
    )
    
    if user_id.isdigit():
        user_filter = or_(user_filter, User.id == int(user_id))
        
    user = db.query(User).filter(user_filter).first()



    if not user:
        # If no user found by loose search, return empty or 404. 
        # Returning empty list is safer for UI not to break.
        return []

    # 2. Fetch notifications
    notifications = db.query(Notification).filter(
        Notification.user_id == user.id
    ).order_by(Notification.created_at.desc()).all()

    return notifications


# -----------------------------
# MARK AS READ
# -----------------------------
@router.put("/{notification_id}/read")
def mark_notification_read(notification_id: int, db: Session = Depends(get_db)):
    notification = db.query(Notification).filter(Notification.id == notification_id).first()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    
    notification.is_read = True
    db.commit()
    return {"message": "Marked as read"}


# -----------------------------
# MARK ALL AS READ
# -----------------------------
@router.put("/user/{user_id}/read-all")
def mark_all_read(user_id: str, db: Session = Depends(get_db)):
    from sqlalchemy import or_
    
    user_filter = (
        (User.student_id == user_id) |
        (User.teacher_id == user_id) |
        (User.email == user_id) |
        (User.name == user_id)
    )
    
    if user_id.isdigit():
        user_filter = or_(user_filter, User.id == int(user_id))
        
    user = db.query(User).filter(user_filter).first()



    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    db.query(Notification).filter(
        Notification.user_id == user.id,
        Notification.is_read == False
    ).update({Notification.is_read: True})
    
    db.commit()
    return {"message": "All notifications marked as read"}
