from database import SessionLocal, engine
from models import Assignment, User, Base

# Ensure tables exist
Base.metadata.create_all(bind=engine)

db = SessionLocal()

# Find a student - simplified, just taking the first one
student = db.query(User).filter(User.role.ilike("student")).first()
if not student:
    print("No student found. Using fallback ID 'S12345'.")
    student_id = "S12345"
else:
    student_id = student.student_id
    print(f"Found student {student.name} ({student_id}). Populating data for them.")

# Assignments matching the frontend mock data
assignments_data = [
    {
        "title": "History Essay: Industrial Revolution",
        "description": "Analyze the social and economic impacts of the Industrial Revolution.",
        "subject": "World History",
        "class_name": "10A",
        "teacher_name": "Mr. Historian",
        "deadline": "2024-10-25",
        "status": "pending",
        "student_id": student_id
    },
    {
        "title": "Calculus Problem Set 3",
        "description": "Complete problems 5 through 20 on page 142.",
        "subject": "Advanced Mathematics",
        "class_name": "12B",
        "teacher_name": "Ms. Mathematician",
        "deadline": "2024-10-28",
        "status": "pending",
        "student_id": student_id
    },
    {
        "title": "Physics Lab Report: Motion",
        "description": "Report on the projectile motion experiment.",
        "subject": "Physics I",
        "class_name": "11A",
        "teacher_name": "Dr. Physicist",
        "deadline": "2024-10-15",
        "status": "graded", 
        "grade": "92/100",
        "feedback": "Excellent data analysis.",
        "student_id": student_id
    }
]

count = 0
for data in assignments_data:
    # Check if already exists to avoid duplicates
    exists = db.query(Assignment).filter(
        Assignment.title == data["title"], 
        Assignment.student_id == student_id
    ).first()
    
    if not exists:
        assign = Assignment(**data)
        db.add(assign)
        count += 1
        print(f"Added assignment: {data['title']}")
    else:
        print(f"Assignment already exists: {data['title']}")

db.commit()
print(f"Successfully added {count} assignments.")
db.close()
