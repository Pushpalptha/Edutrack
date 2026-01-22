from database import SessionLocal
from models import Assignment, User

db = SessionLocal()

assignments = db.query(Assignment).all()

if not assignments:
    print("No assignments found in the database.")
else:
    print(f"Found {len(assignments)} assignments:")
    for a in assignments:
        # Try to find the user name for this student_id
        student = db.query(User).filter(User.student_id == a.student_id).first()
        student_name = student.name if student else "Unknown User"
        
        print(f"- ID: {a.id} | Title: '{a.title}' | Stored for Student ID: {a.student_id} (Name: {student_name}) | Status: {a.status}")

db.close()
