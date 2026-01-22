import sys
import os
from datetime import datetime, date

# Add the project root to sys.path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal
from models import Timetable

def seed():
    db = SessionLocal()
    try:
        # Sample for today (Jan 20, 2026)
        today = date(2026, 1, 20)
        
        # Sample for December 2025 (default view in page.tsx)
        dec_date = date(2025, 12, 15)
        
        samples = [
            # Today
            {"date": today, "period": 1, "teacher": "Mr. Smith", "subject": "Mathematics", "start_time": "09:00", "end_time": "09:45"},
            {"date": today, "period": 2, "teacher": "Ms. Johnson", "subject": "Science", "start_time": "09:45", "end_time": "10:30"},
            {"date": today, "period": 4, "teacher": "Mr. Brown", "subject": "History", "start_time": "11:30", "end_time": "12:15"},
            {"date": today, "period": 5, "teacher": "Ms. Davis", "subject": "English", "start_time": "12:15", "end_index": "13:00"},
            
            # Dec date
            {"date": dec_date, "period": 1, "teacher": "Mr. Smith", "subject": "Mathematics", "start_time": "09:00", "end_time": "09:45"},
            {"date": dec_date, "period": 2, "teacher": "Ms. Johnson", "subject": "Science", "start_time": "09:45", "end_time": "10:30"},
            {"date": dec_date, "period": 4, "teacher": "Mr. Wilson", "subject": "Geography", "start_time": "11:30", "end_time": "12:15"},
        ]
        
        for s in samples:
            # Check if exists
            exists = db.query(Timetable).filter(
                Timetable.date == s["date"],
                Timetable.period == s["period"]
            ).first()
            if not exists:
                new_entry = Timetable(
                    date=s["date"],
                    period=s["period"],
                    teacher=s["teacher"],
                    subject=s["subject"],
                    start_time=s["start_time"],
                    end_time=s["end_time"]
                )
                db.add(new_entry)
        
        db.commit()
        print("Seeded successfully!")
    except Exception as e:
        print(f"Error seeding: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed()
