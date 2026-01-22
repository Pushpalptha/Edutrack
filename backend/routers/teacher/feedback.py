from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from typing import List, Optional
import models
import schemas
from database import get_db
from datetime import datetime

router = APIRouter(
    prefix="/feedback",
    tags=["feedback"],
)

@router.post("/", response_model=schemas.Feedback)
def submit_feedback(feedback: schemas.FeedbackCreate, db: Session = Depends(get_db)):
    db_feedback = models.Feedback(
        user_id=feedback.user_id,
        title=feedback.title,
        description=feedback.description,
        subject=feedback.subject,
        role=feedback.role,
        status="pending",
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    db.add(db_feedback)
    db.commit()
    db.refresh(db_feedback)
    return db_feedback

@router.get("/", response_model=List[schemas.Feedback])
def list_feedback(
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db),
    x_user_role: Optional[str] = Header(None),
    x_user_id: Optional[str] = Header(None)
):
    query = db.query(models.Feedback)
    if x_user_role:
        query = query.filter(models.Feedback.role == x_user_role)
    if x_user_id:
        query = query.filter(models.Feedback.user_id == x_user_id)
        
    return query.offset(skip).limit(limit).all()

@router.get("/{feedback_id}", response_model=schemas.Feedback)
def get_feedback_detail(feedback_id: int, db: Session = Depends(get_db)):
    db_feedback = db.query(models.Feedback).filter(models.Feedback.id == feedback_id).first()
    if db_feedback is None:
        raise HTTPException(status_code=404, detail="Feedback not found")
    return db_feedback

@router.put("/{feedback_id}/status", response_model=schemas.Feedback)
def update_status(feedback_id: int, status_update: schemas.FeedbackUpdateStatus, db: Session = Depends(get_db)):
    db_feedback = db.query(models.Feedback).filter(models.Feedback.id == feedback_id).first()
    if not db_feedback:
        raise HTTPException(status_code=404, detail="Feedback not found")
    
    db_feedback.status = status_update.status
    db.commit()
    db.refresh(db_feedback)
    return db_feedback

@router.post("/{feedback_id}/reply", response_model=schemas.Reply)
async def add_reply(feedback_id: int, reply: schemas.ReplyCreate, db: Session = Depends(get_db)):
    db_feedback = db.query(models.Feedback).filter(models.Feedback.id == feedback_id).first()
    if not db_feedback:
        raise HTTPException(status_code=404, detail="Feedback not found")

    db_reply = models.Reply(
        feedback_id=feedback_id,
        message=reply.message,
        sender_role=reply.role, # Fixed to sender_role if that's what model expects
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
    db.add(db_reply)
    db.commit()
    db.refresh(db_reply)

    # --- NOTIFICATION LOGIC ---
    try:
        from utils.notifications import create_notification
        from models import User
        # The user_id in Feedback model might be a string (student_id/email) or int
        # We need to find the actual User numeric ID
        target_user = db.query(User).filter(
            (User.id.cast(models.String) == db_feedback.user_id) | 
            (User.student_id == db_feedback.user_id) | 
            (User.email == db_feedback.user_id)
        ).first()

        if target_user:
            await create_notification(
                db=db,
                user_id=target_user.id,
                title="New Reply to your Feedback",
                message=f"Someone replied to your feedback: '{db_feedback.title}'",
                notification_type="info"
            )
    except Exception as e:
        print(f"Failed to send feedback reply notification: {e}")

    return db_reply

