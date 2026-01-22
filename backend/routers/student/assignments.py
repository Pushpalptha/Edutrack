from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
from datetime import date, datetime

from database import get_db
from models import Assignment
from schemas import Assignment as AssignmentSchema, AssignmentCreate, AssignmentUpdate

router = APIRouter(
    tags=["Assignments"],
    responses={404: {"description": "Not found"}},
)

@router.get("/student/{student_id}", response_model=List[AssignmentSchema])
def get_student_assignments(student_id: str, db: Session = Depends(get_db)):
    from models import User, StudentModel
    
    # 1. Resolve student and their class
    user = db.query(User).filter(User.student_id == student_id).first()
    student_class = None
    if user:
         sm = db.query(StudentModel).filter(StudentModel.roll_no == user.student_id).first()
         if sm:
             student_class = sm.class_name

    # 2. Fetch assignments specifically for this student OR class-wide for their class
    query = db.query(Assignment).filter(
        (Assignment.student_id == student_id) |
        ((Assignment.student_id == "CLASS_WIDE") & (Assignment.class_name == student_class) if student_class else False)
    )
    
    assignments = query.order_by(Assignment.deadline.asc()).all()
    return assignments


@router.post("/", response_model=AssignmentSchema)
def create_assignment(assignment: AssignmentCreate, db: Session = Depends(get_db)):
    # Convert Pydantic model to DB model
    # model_dump() is for Pydantic v2, dict() for v1. Using dict() for broader compat or model_dump if v2 confirmed.
    # Safe to use attributes directly:
    db_assignment = Assignment(
        title=assignment.title,
        description=assignment.description,
        subject=assignment.subject,
        class_name=assignment.class_name,
        teacher_name=assignment.teacher_name,
        deadline=assignment.deadline,
        status=assignment.status,
        student_id=assignment.student_id
    )
    db.add(db_assignment)
    db.commit()
    db.refresh(db_assignment)
    return db_assignment

@router.put("/{assignment_id}", response_model=AssignmentSchema)
async def update_assignment_status(assignment_id: int, assignment_update: AssignmentUpdate, db: Session = Depends(get_db)):
    db_assignment = db.query(Assignment).filter(Assignment.id == assignment_id).first()
    if not db_assignment:
        raise HTTPException(status_code=404, detail="Assignment not found")
    
    # Update fields that are provided
    update_data = assignment_update.dict(exclude_unset=True)
    old_status = db_assignment.status
    for key, value in update_data.items():
        setattr(db_assignment, key, value)

    new_status = db_assignment.status
    db.commit()
    db.refresh(db_assignment)

    # --- NOTIFICATION LOGIC ---
    if old_status != "submitted" and new_status == "submitted":
        try:
            from utils.notifications import create_notification
            from models import User
            
            # 1. Find the teacher to notify
            teacher = None
            if db_assignment.teacher_id:
                # Try by numeric ID
                if str(db_assignment.teacher_id).isdigit():
                    teacher = db.query(User).filter(User.id == int(db_assignment.teacher_id)).first()
                
                # Fallback to teacher_id string
                if not teacher:
                    teacher = db.query(User).filter(User.teacher_id == db_assignment.teacher_id).first()

            # 2. Find the student name for the message
            student_user = db.query(User).filter(User.student_id == db_assignment.student_id).first()
            student_name = student_user.name if student_user else f"Student {db_assignment.student_id}"

            if teacher:
                await create_notification(
                    db=db,
                    user_id=teacher.id,
                    title="Assignment Submitted",
                    message=f"Student {student_name} has submitted the assignment: '{db_assignment.title}'.",
                    notification_type="success"
                )
        except Exception as e:
            print(f"Failed to notify teacher: {e}")

    return db_assignment


