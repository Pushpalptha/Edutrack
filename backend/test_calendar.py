from sqlalchemy.orm import Session
from database import SessionLocal, engine, Base
from models import CalendarEvent

# Ensure table creation just in case
Base.metadata.create_all(bind=engine)

def test_calendar():
    db: Session = SessionLocal()
    try:
        # Create
        print("Creating test event...")
        new_event = CalendarEvent(title="Test Event", start="2025-01-01T10:00:00Z", end="2025-01-01T11:00:00Z")
        db.add(new_event)
        db.commit()
        db.refresh(new_event)
        print(f"Created event: {new_event.id} - {new_event.title}")

        # Read
        print("Reading events...")
        events = db.query(CalendarEvent).all()
        for e in events:
            print(f"- {e.id}: {e.title} ({e.start} to {e.end})")
            
        # Delete test event
        db.delete(new_event)
        db.commit()
        print("Deleted test event.")
        
    except Exception as e:
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    test_calendar()
