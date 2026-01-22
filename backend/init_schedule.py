from sqlalchemy.orm import Session
from database import SessionLocal, engine, Base
from models import ClassSchedule

# Ensure table creation
Base.metadata.create_all(bind=engine)

def init_schedule():
    db: Session = SessionLocal()
    try:
        # Check if empty
        if db.query(ClassSchedule).count() > 0:
            print("Schedule already populated.")
            return

        print("Populating schedule...")
        
        # Mock Data from frontend, assigned to S004 and S001
        items = [
            # Monday
            {"day": "Monday", "startTime": "08:30", "endTime": "09:30", "subject": "Math", "class_name": "10-A", "room": "101", "type": "class"},
            {"day": "Monday", "startTime": "09:30", "endTime": "10:30", "subject": "Physics", "class_name": "10-A", "room": "102", "type": "class"},
            {"day": "Monday", "startTime": "10:30", "endTime": "11:00", "subject": "Break", "class_name": "", "room": "", "type": "break"},
            {"day": "Monday", "startTime": "11:00", "endTime": "12:00", "subject": "Library", "class_name": "", "room": "Lib", "type": "duty"},
            
            # Tuesday
            {"day": "Tuesday", "startTime": "08:30", "endTime": "09:30", "subject": "English", "class_name": "10-A", "room": "201", "type": "class"},
            {"day": "Tuesday", "startTime": "09:30", "endTime": "10:30", "subject": "Chemistry", "class_name": "10-A", "room": "Lab 1", "type": "class"},
            
            # Wednesday
            {"day": "Wednesday", "startTime": "13:00", "endTime": "14:00", "subject": "History", "class_name": "11-C", "room": "301", "type": "class"},
        ]

        for student_id in ["S001", "S004"]:
            for item in items:
                new_item = ClassSchedule(
                    day=item["day"],
                    startTime=item["startTime"],
                    endTime=item["endTime"],
                    subject=item["subject"],
                    class_name=item["class_name"],
                    room=item["room"],
                    type=item["type"],
                    student_id=student_id
                )
                db.add(new_item)
        
        db.commit()
        print("Schedule populated for S001 and S004.")

    except Exception as e:
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    init_schedule()
