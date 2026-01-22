import sys
import os
from sqlalchemy.orm import Session
from datetime import datetime

# Add the current directory to sys.path to import database and models
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from database import SessionLocal
from models import Holiday

FESTIVALS = [
    {"date": "2025-01-01", "name": "New Year's Day (2025)"},
    {"date": "2025-12-25", "name": "Christmas (2025)"},
    {"date": "2026-01-01", "name": "New Year's Day"},
    {"date": "2026-01-14", "name": "Makar Sankranti"},
    {"date": "2026-01-26", "name": "Republic Day"},
    {"date": "2026-03-14", "name": "Holi"},
    {"date": "2026-03-31", "name": "Eid ul-Fitr"},
    {"date": "2026-04-10", "name": "Ram Navami"},
    {"date": "2026-04-18", "name": "Good Friday"},
    {"date": "2026-08-15", "name": "Independence Day"},
    {"date": "2026-08-16", "name": "Janmashtami"},
    {"date": "2026-09-05", "name": "Ganesh Chaturthi"},
    {"date": "2026-10-02", "name": "Gandhi Jayanti"},
    {"date": "2026-10-20", "name": "Diwali"},
    {"date": "2026-12-25", "name": "Christmas"},
]

def seed_festivals():
    db = SessionLocal()
    try:
        print("Starting to seed festivals...")
        count = 0
        for fest in FESTIVALS:
            # Check if holiday already exists
            exists = db.query(Holiday).filter(
                Holiday.date == fest["date"],
                Holiday.name == fest["name"]
            ).first()
            
            if not exists:
                new_holiday = Holiday(
                    date=fest["date"],
                    name=fest["name"],
                    description="Google Festivals Sync"
                )
                db.add(new_holiday)
                count += 1
        
        db.commit()
        print(f"Successfully seeded {count} festivals into the database.")
    except Exception as e:
        print(f"Error seeding festivals: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_festivals()
