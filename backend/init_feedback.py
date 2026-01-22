from sqlalchemy.orm import Session
from database import SessionLocal, engine, Base
from models import Feedback
import time

Base.metadata.create_all(bind=engine)

def init_feedback():
    db: Session = SessionLocal()
    try:
        if db.query(Feedback).count() > 0:
            print("Feedback already populated.")
            return

        print("Populating feedback...")
        
        feedbacks = [
            {
                "feedback_type": "App",
                "message": "Great dashboard!",
                "description": "I really like the new design.",
                "role": "Student", 
                "attachment_url": None,
                "user_id": "S004"
            },
            {
                "feedback_type": "Teacher",
                "message": "Physics class pace",
                "description": "The physics class is moving a bit too fast.",
                "role": "Student",
                "attachment_url": None,
                "user_id": "S004"
            }
        ]

        for f in feedbacks:
            new_fb = Feedback(
                feedback_type=f["feedback_type"],
                message=f["message"],
                description=f["description"],
                role=f["role"],
                attachment_url=f["attachment_url"],
                user_id=f["user_id"],
                created_at=str(time.time())
            )
            db.add(new_fb)
        
        db.commit()
        print("Feedback populated.")

    except Exception as e:
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    init_feedback()
