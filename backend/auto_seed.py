from sqlalchemy.orm import Session
from database import SessionLocal
from models import User, Notification
import datetime

def seed():
    db: Session = SessionLocal()
    logs = []
    try:
        u1 = db.query(User).filter(User.name == "student1").first()
        if u1:
            # Add a specific assignment notification
            n1 = Notification(
                user_id=u1.id,
                title="New Assignment Assigned",
                message="New assignment 'dsfd' for maths has been assigned. Due: 2026-01-28",
                type="alert",
                is_read=False,
                created_at=datetime.datetime.utcnow()
            )
            db.add(n1)
            db.commit()
            logs.append(f"Created 'New Assignment Assigned' notification for {u1.name}")
        else:
            logs.append("Student1 not found")
    except Exception as e:
        logs.append(f"Error: {e}")
        db.rollback()
    finally:
        db.close()
    return logs

if __name__ == "__main__":
    seed()
