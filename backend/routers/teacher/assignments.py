from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import List, Optional
import os
import shutil
from datetime import datetime

from database import get_db
import models
import schemas

router = APIRouter(
    tags=["Teacher Assignments"],
    responses={404: {"description": "Not found"}},
)

UPLOAD_DIR = "uploads/assignments"
if not os.path.exists(UPLOAD_DIR):
    os.makedirs(UPLOAD_DIR)

@router.post("/")
async def create_teacher_assignment(
    title: str = Form(...),
    description: str = Form(""),
    class_name: str = Form(...),
    subject: str = Form(...),
    due_date: str = Form(""),

    total_marks: str = Form("100"),
    teacher_id: Optional[str] = Form(None),
    teacher_name: Optional[str] = Form(None),
    file: Optional[UploadFile] = File(None),
    db: Session = Depends(get_db)
):
    created_assignments = []
    file_path = None

    if file:
        file_extension = os.path.splitext(file.filename)[1]
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_filename = f"{title.replace(' ', '_')}_{timestamp}{file_extension}"
        file_path = os.path.join(UPLOAD_DIR, safe_filename)
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

    # 2. Find all students in the class
    students = db.query(models.StudentModel).filter(models.StudentModel.class_name == class_name).all()
    
    # If no students found in StudentModel, maybe check by class name in User table or just create a 'template' assignment
    # The teacher dashboard expects it to be 'stored'. For now, let's create a record for each student found.
    # If no students found, we'll create at least one generic one for the class name so it shows up.
    
    created_assignments = []
    
    if not students:
        # Fallback: Create a single record with no specific student_id if no students match the class
        # (Though models.Assignment currently requires student_id, we'll use a placeholder or handle it)
        # Actually, let's just warn or handle it gracefully.
        db_assignment = models.Assignment(
            title=title,
            description=description,
            subject=subject,
            class_name=class_name,
            teacher_name=teacher_name,
            deadline=due_date,
            status="pending",
            total_marks=total_marks,
            file_path=file_path,
            student_id="CLASS_WIDE", # Placeholder for class-wide if no students
            teacher_id=teacher_id
        )
        db.add(db_assignment)
        created_assignments.append(db_assignment)
    else:
        for student in students:
            db_assignment = models.Assignment(
                title=title,
                description=description,
                subject=subject,
                class_name=class_name,
                teacher_name=teacher_name,
                deadline=due_date,
                status="pending",
                total_marks=total_marks,
                file_path=file_path,
                student_id=student.roll_no, # Using roll_no as identifier for now
                teacher_id=teacher_id
            )
            db.add(db_assignment)
            created_assignments.append(db_assignment)
    
    db.commit()

    # --- NOTIFICATION LOGIC ---
    try:
        from utils.notifications import create_notification
        
        # Get all roll numbers from the created assignments
        student_roll_nos = [a.student_id for a in created_assignments if a.student_id]
        
        # Find Users matching these roll numbers
        users_to_notify = db.query(models.User).filter(models.User.student_id.in_(student_roll_nos)).all()
        
        for user in users_to_notify:
            await create_notification(
                db=db,
                user_id=user.id,
                title="New Assignment Assigned",
                message=f"New assignment \'{title}\' for {subject} has been assigned. Due: {due_date}",
                notification_type="alert"
            )
            
    except Exception as e:
        print(f"Failed to send notifications: {e}")
        # Don't fail the request if notifications fail

    
    return {"message": f"Assignment created and distributed to {len(created_assignments)} students/groups", "count": len(created_assignments)}
