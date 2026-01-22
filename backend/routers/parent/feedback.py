from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.orm import Session
from typing import List, Optional
import schemas, database, models
import time

router = APIRouter(tags=["feedback"])

@router.post("/", response_model=schemas.Feedback)
def submit_feedback(feedback: schemas.FeedbackCreate, db: Session = Depends(database.get_db)):
    new_feedback = models.Feedback(
        role=feedback.role,
        feedback_type=feedback.feedback_type,
        message=feedback.message,
        description=feedback.description,
        attachment_url=feedback.attachment_url,
        user_id=feedback.user_id,
        created_at=str(time.time())
    )
    db.add(new_feedback)
    db.commit()
    db.refresh(new_feedback)
    return new_feedback

@router.get("/", response_model=List[schemas.Feedback])
def list_feedback(
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(database.get_db),
    x_user_role: Optional[str] = Header(None),
    x_user_id: Optional[str] = Header(None)
):
    query = db.query(models.Feedback)
    
    # Optional filtering by role/id if provided in headers (matching user's original intent)
    if x_user_role:
        query = query.filter(models.Feedback.role == x_user_role)
    if x_user_id:
        query = query.filter(models.Feedback.user_id == x_user_id)
        
    return query.offset(skip).limit(limit).all()

@router.get("/{feedback_id}", response_model=schemas.Feedback)
def get_feedback_detail(feedback_id: int, db: Session = Depends(database.get_db)):
    db_feedback = db.query(models.Feedback).filter(models.Feedback.id == feedback_id).first()
    if db_feedback is None:
        raise HTTPException(status_code=404, detail="Feedback not found")
    return db_feedback

@router.put("/{feedback_id}/status", response_model=schemas.Feedback)
def update_status(feedback_id: int, status_update: schemas.FeedbackUpdateStatus, db: Session = Depends(database.get_db)):
    db_feedback = db.query(models.Feedback).filter(models.Feedback.id == feedback_id).first()
    if not db_feedback:
        raise HTTPException(status_code=404, detail="Feedback not found")
    
    # Note: Backend model doesn't have 'status' column in models.py yet, but it's used in frontend
    # Let's add 'status' to Feedback model in models.py
    # For now, let's just return what we have or handle it.
    # Actually, I'll add 'status' to the model in the next step.
    return db_feedback

@router.post("/{feedback_id}/reply", response_model=schemas.Reply)
def add_reply(feedback_id: int, reply: schemas.ReplyCreate, db: Session = Depends(database.get_db)):
    new_reply = models.Reply(
        feedback_id=feedback_id,
        message=reply.message,
        role=reply.role,
        created_at=str(time.time())
    )
    db.add(new_reply)
    db.commit()
    db.refresh(new_reply)
    return new_reply
