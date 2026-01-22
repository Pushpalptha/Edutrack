from fastapi import APIRouter, Depends, HTTPException, Header
from typing import List, Optional
from sqlalchemy.orm import Session
from database import get_db
from models import Feedback, Reply, Attachment
from services.ai_utils import analyze_sentiment
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(
    prefix="/admin/feedback",
    tags=["Admin Feedback"],
    responses={404: {"description": "Not found"}},
)

# --- Schemas ---
class AttachmentCreate(BaseModel):
    file_url: str
    file_type: str

class FeedbackCreate(BaseModel):
    feedback_type: str
    message: str
    description: Optional[str] = None
    user_id: str
    user_role: str
    attachments: List[AttachmentCreate] = []

class FeedbackUpdateStatus(BaseModel):
    status: str

class ReplyCreate(BaseModel):
    message: str
    sender_role: str

# --- Endpoints ---

@router.post("/")
def submit_feedback(feedback_in: FeedbackCreate, db: Session = Depends(get_db)):
    # AI Analysis
    ai_result = analyze_sentiment(feedback_in.message + " " + (feedback_in.description or ""))
    
    db_feedback = Feedback(
        feedback_type=feedback_in.feedback_type,
        message=feedback_in.message,
        description=feedback_in.description,
        user_id=feedback_in.user_id,
        role=feedback_in.user_role,
        sentiment_score=ai_result["sentiment_score"],
        is_urgent=ai_result["is_urgent"]
    )
    db.add(db_feedback)
    db.commit()
    db.refresh(db_feedback)
    
    # Add attachments
    for att_in in feedback_in.attachments:
        db_att = Attachment(
            feedback_id=db_feedback.id,
            file_url=att_in.file_url,
            file_type=att_in.file_type
        )
        db.add(db_att)
    
    db.commit()
    db.refresh(db_feedback)
    return db_feedback

@router.get("/")
def list_feedback(
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db),
    x_user_role: Optional[str] = Header(None),
    x_user_id: Optional[str] = Header(None)
):
    query = db.query(Feedback)
    
    if x_user_role == "Parent/Student" and x_user_id:
        query = query.filter(Feedback.user_id == x_user_id)
        
    results = query.order_by(Feedback.created_at.desc()).offset(skip).limit(limit).all()
    return results

@router.get("/{feedback_id}")
def get_feedback_detail(feedback_id: int, db: Session = Depends(get_db)):
    db_feedback = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if not db_feedback:
        raise HTTPException(status_code=404, detail="Feedback not found")
    
    return {
        "id": db_feedback.id,
        "feedback_type": db_feedback.feedback_type,
        "message": db_feedback.message,
        "description": db_feedback.description,
        "role": db_feedback.role,
        "user_id": db_feedback.user_id,
        "status": db_feedback.status,
        "sentiment_score": db_feedback.sentiment_score,
        "is_urgent": db_feedback.is_urgent,
        "created_at": db_feedback.created_at,
        "replies": db_feedback.replies,
        "attachments": db_feedback.attachments
    }

@router.put("/{feedback_id}/status")
def update_status(feedback_id: int, status_update: FeedbackUpdateStatus, db: Session = Depends(get_db)):
    db_feedback = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if not db_feedback:
        raise HTTPException(status_code=404, detail="Feedback not found")
    
    db_feedback.status = status_update.status
    db_feedback.updated_at = datetime.utcnow()
    db.add(db_feedback)
    db.commit()
    db.refresh(db_feedback)
    return db_feedback

@router.post("/{feedback_id}/reply")
async def add_reply(feedback_id: int, reply_in: ReplyCreate, db: Session = Depends(get_db)):
    db_feedback = db.query(Feedback).filter(Feedback.id == feedback_id).first()
    if not db_feedback:
        raise HTTPException(status_code=404, detail="Feedback not found")
    
    db_reply = Reply(
        feedback_id=feedback_id,
        sender_role=reply_in.sender_role,
        message=reply_in.message,
        created_at=datetime.utcnow()
    )
    db.add(db_reply)
    db.commit()
    db.refresh(db_reply)

    # --- NOTIFICATION LOGIC ---
    try:
        from utils.notifications import create_notification
        from models import User
        
        # Resolve user_id from Feedback (could be string student_id/email)
        target_user = db.query(User).filter(
            (User.id.cast(models.String) == db_feedback.user_id) | 
            (User.student_id == db_feedback.user_id) | 
            (User.email == db_feedback.user_id)
        ).first()

        if target_user:
            await create_notification(
                db=db,
                user_id=target_user.id,
                title="Admin Replied to Feedback",
                message=f"An administrator has replied to your feedback: '{db_feedback.message[:30]}...'",
                notification_type="info"
            )
    except Exception as e:
        print(f"Failed to send admin feedback reply notification: {e}")

    return db_reply

