from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Teacher, User, UserRole
from auth_utils import get_current_active_user, get_password_hash
from pydantic import BaseModel

router = APIRouter(prefix="/admin/teachers", tags=["Admin Teachers"])

class TeacherCreate(BaseModel):
    email: str
    password: str
    full_name: str
    subject_specialization: str

@router.post("/", response_model=dict)
async def create_teacher(
    teacher_data: TeacherCreate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    # 1. Check if user already exists
    existing_user = db.query(User).filter(User.email == teacher_data.email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    # 2. Create User account
    new_user = User(
        email=teacher_data.email,
        hashed_password=get_password_hash(teacher_data.password),
        name=teacher_data.full_name, # Map full_name to name
        role=UserRole.TEACHER,
        is_active=True
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # 3. Create Teacher profile linked to User
    new_teacher = Teacher(
        user_id=new_user.id,
        subject_specialization=teacher_data.subject_specialization,
        full_name=teacher_data.full_name
    )
    db.add(new_teacher)
    db.commit()
    db.refresh(new_teacher)

    return {
        "id": new_teacher.id,
        "user_id": new_teacher.user_id,
        "subject_specialization": new_teacher.subject_specialization,
        "full_name": new_teacher.full_name
    }

class TeacherReadWithDetails(BaseModel):
    id: int
    user_id: int
    subject_specialization: str
    full_name: str
    email: str

@router.get("/", response_model=List[TeacherReadWithDetails])
async def read_teachers(
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    results = db.query(Teacher, User).join(User, Teacher.user_id == User.id).offset(skip).limit(limit).all()
    
    teachers_with_details = []
    for teacher, user in results:
        teachers_with_details.append(TeacherReadWithDetails(
            id=teacher.id,
            user_id=teacher.user_id,
            subject_specialization=teacher.subject_specialization,
            full_name=teacher.full_name or user.name,
            email=user.email or ""
        ))
    
    return teachers_with_details

@router.get("/{teacher_id}", response_model=dict)
async def read_teacher(
    teacher_id: int, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    teacher = db.query(Teacher).filter(Teacher.id == teacher_id).first()
    if not teacher:
        raise HTTPException(status_code=404, detail="Teacher not found")
    return {
        "id": teacher.id,
        "user_id": teacher.user_id,
        "subject_specialization": teacher.subject_specialization,
        "full_name": teacher.full_name
    }

@router.get("/stats/availability")
async def get_teacher_availability(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    # Total teachers
    total_count = db.query(Teacher).count()
    
    # "Present" - for now, let's assume 90% are present
    present_count = int(total_count * 0.9)
    if total_count > 0 and present_count == 0:
        present_count = 1
        
    return {
        "total": total_count,
        "present": present_count,
        "absent": max(0, total_count - present_count)
    }
