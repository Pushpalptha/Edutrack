from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from database import get_db
from models import Feedback
from schemas import FeedbackCreate, Feedback as FeedbackSchema

router = APIRouter()

@router.post("/", response_model=FeedbackSchema)
def create_feedback(feedback: FeedbackCreate, db: Session = Depends(get_db)):
    new_feedback = Feedback(
        role=feedback.role,
        feedback_type=feedback.feedback_type,
        message=feedback.message,
        description=feedback.description,
        attachment_url=feedback.attachment_url,
    )
    db.add(new_feedback)
    db.commit()
    db.refresh(new_feedback)
    return new_feedback

@router.get("/", response_model=List[FeedbackSchema])
def get_feedback(db: Session = Depends(get_db)):
    # Returns all feedback. Could add filtering by role/status later if needed.
    return db.query(Feedback).all()
