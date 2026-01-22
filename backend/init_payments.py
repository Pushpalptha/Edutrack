from sqlalchemy.orm import Session
from database import SessionLocal, engine, Base
from models import Payment

Base.metadata.create_all(bind=engine)

def init_payments():
    db: Session = SessionLocal()
    try:
        # Check if empty for S004
        if db.query(Payment).filter(Payment.student_id == "S004").count() > 0:
            print("Payments already populated.")
            return

        print("Populating payments...")
        
        payments = [
            {"description": "Semester 1 Tuition", "amount": 12000, "dueDate": "2025-08-15", "status": "paid", "student_id": "S004"},
            {"description": "Library Fee", "amount": 500, "dueDate": "2025-09-01", "status": "paid", "student_id": "S004"},
            {"description": "Semester 2 Tuition", "amount": 12000, "dueDate": "2026-01-15", "status": "pending", "student_id": "S004"},
            {"description": "Lab Fee", "amount": 750, "dueDate": "2026-02-01", "status": "pending", "student_id": "S004"},
            
            # S001 data
            {"description": "Semester 1 Tuition", "amount": 12000, "dueDate": "2025-08-15", "status": "paid", "student_id": "S001"},
            {"description": "Bus Fee", "amount": 1000, "dueDate": "2026-01-10", "status": "overdue", "student_id": "S001"},
        ]

        for p in payments:
            new_payment = Payment(
                description=p["description"],
                amount=p["amount"],
                dueDate=p["dueDate"],
                status=p["status"],
                student_id=p["student_id"]
            )
            db.add(new_payment)
        
        db.commit()
        print("Payments populated.")

    except Exception as e:
        print(f"Error: {e}")
    finally:
        db.close()

if __name__ == "__main__":
    init_payments()
