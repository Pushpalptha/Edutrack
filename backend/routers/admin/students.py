from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import Student, User, UserRole, ClassSession
from auth_utils import get_current_active_user
from pydantic import BaseModel
from auth_utils import get_password_hash
import pandas as pd
import io
from fastapi import UploadFile, File
from fastapi.responses import StreamingResponse, Response

router = APIRouter(prefix="/admin/students", tags=["Admin Students"])

class StudentCreate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    full_name: Optional[str] = None
    class_id: str = "Unassigned"
    roll_number: Optional[str] = None
    roll_no: Optional[str] = None # Alias
    email: Optional[str] = None
    password: Optional[str] = None
    parent_email: Optional[str] = None
    parent_phone: Optional[str] = None

@router.get("/", response_model=List[dict])
async def read_students(
    skip: int = 0, 
    limit: int = 100, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    try:
        students = db.query(Student).offset(skip).limit(limit).all()
        results = []
        for s in students:
            results.append({
                "id": s.id,
                "user_id": s.user_id,
                "roll_no": s.roll_no,
                "class_id": s.class_id,
                "first_name": s.first_name,
                "last_name": s.last_name,
                "parent_email": s.parent_email,
                "parent_phone": s.parent_phone
            })
        return results
    except Exception as e:
        print(f"ERROR in read_students: {e}")
        raise HTTPException(status_code=500, detail=f"Backend Error: {str(e)}")

@router.get("/{student_id}", response_model=dict)
async def read_student(
    student_id: int, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return {
        "id": student.id,
        "user_id": student.user_id,
        "roll_no": student.roll_no,
        "class_id": student.class_id,
        "first_name": student.first_name,
        "last_name": student.last_name,
        "parent_email": student.parent_email,
        "parent_phone": student.parent_phone
    }

@router.post("/", response_model=dict)
async def create_student(
    student_data: StudentCreate, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    # 0. Normalize inputs
    roll_num = student_data.roll_number or student_data.roll_no
    if not roll_num:
         raise HTTPException(status_code=400, detail="Roll number is required")

    # Name Handling
    if student_data.full_name:
        parts = student_data.full_name.split(" ", 1)
        f_name = parts[0]
        l_name = parts[1] if len(parts) > 1 else ""
    else:
        f_name = student_data.first_name or ""
        l_name = student_data.last_name or ""
    
    full_name = student_data.full_name or f"{f_name} {l_name}".strip()

    # 1. Credentials
    email = student_data.email or f"student.{roll_num.lower()}@school.edu"
    password = student_data.password or "student123"

    # 2. Check if user already exists
    existing_user = db.query(User).filter(User.email == email).first()
    if existing_user:
        raise HTTPException(status_code=400, detail=f"User with email {email} already exists")

    # 3. Check if roll number exists
    existing_student = db.query(Student).filter(Student.roll_no == roll_num).first()
    if existing_student:
        raise HTTPException(status_code=400, detail=f"Roll number {roll_num} already assigned")

    # 4. Create User account
    new_user = User(
        email=email,
        hashed_password=get_password_hash(password),
        name=full_name,
        role=UserRole.STUDENT,
        is_active=True
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    # 5. Create Student profile linked to User
    new_student = Student(
        user_id=new_user.id,
        roll_no=roll_num,
        class_id=student_data.class_id,
        first_name=f_name,
        last_name=l_name,
        parent_email=student_data.parent_email,
        parent_phone=student_data.parent_phone
    )
    db.add(new_student)
    db.commit()
    db.refresh(new_student)

    return {
        "id": new_student.id,
        "user_id": new_student.user_id,
        "roll_no": new_student.roll_no,
        "class_id": new_student.class_id,
        "first_name": new_student.first_name,
        "last_name": new_student.last_name,
        "parent_email": new_student.parent_email,
        "parent_phone": new_student.parent_phone
    }

@router.get("/class/{class_id}", response_model=List[dict])
async def get_students_by_class(
    class_id: str,
    db: Session = Depends(get_db)
):
    # Mock some data for the specific class requested
    return [
        {"student_id": "S101", "first_name": "John", "last_name": "Doe", "roll_number": "101", "parent_email": "john.doe@p.com"},
        {"student_id": "S102", "first_name": "Jane", "last_name": "Smith", "roll_number": "102", "parent_email": "jane.smith@p.com"},
    ]

@router.delete("/{student_id}")
async def delete_student(
    student_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    student = db.query(Student).filter(Student.id == student_id).first()
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
        
    user = db.query(User).filter(User.id == student.user_id).first()
    
    db.delete(student)
    if user:
        db.delete(user)
        
    db.commit()
    return {"ok": True}

@router.get("/template/download")
async def download_template():
    """Generates a sample CSV template for student import"""
    df = pd.DataFrame({
        "first_name": ["John", "Jane"],
        "last_name": ["Doe", "Smith"],
        "class_id": ["10A", "10B"],
        "roll_no": ["S101", "S102"],
        "parent_email": ["parent1@example.com", "parent2@example.com"],
        "parent_phone": ["1234567890", "0987654321"]
    })
    
    stream = io.StringIO()
    df.to_csv(stream, index=False)
    
    response = Response(content=stream.getvalue(), media_type="text/csv")
    response.headers["Content-Disposition"] = "attachment; filename=student_import_template.csv"
    return response

@router.post("/import")
async def import_students_excel(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """Bulk import students from CSV or Excel file"""
    try:
        content = await file.read()
        if file.filename.endswith('.csv'):
            df = pd.read_csv(io.BytesIO(content))
        else:
            df = pd.read_excel(io.BytesIO(content))

        # Expected columns: first_name, last_name, class_id, roll_no, parent_email, parent_phone
        required_cols = ["first_name", "last_name", "class_id", "roll_no", "parent_email", "parent_phone"]
        for col in required_cols:
            if col not in df.columns:
                raise HTTPException(status_code=400, detail=f"Missing required column: {col}")

        created_count = 0
        errors = []

        for _, row in df.iterrows():
            try:
                # 1. Check if roll number exists
                roll_num = str(row['roll_no']).strip()
                existing_student = db.query(Student).filter(Student.roll_no == roll_num).first()
                if existing_student:
                    errors.append(f"Roll number {roll_num} already exists. Skipping.")
                    continue

                # 2. Check if email exists (generated)
                email = f"student.{roll_num.lower()}@school.edu"
                existing_user = db.query(User).filter(User.email == email).first()
                if existing_user:
                    errors.append(f"Email {email} already exists for roll {roll_num}. Skipping.")
                    continue

                # 3. Create User account
                full_name = f"{row['first_name']} {row['last_name']}".strip()
                new_user = User(
                    email=email,
                    hashed_password=get_password_hash("student123"), # Default password
                    name=full_name,
                    role=UserRole.STUDENT,
                    is_active=True
                )
                db.add(new_user)
                db.flush() # Get user ID before commit

                # 4. Create Student profile
                new_student = Student(
                    user_id=new_user.id,
                    roll_no=roll_num,
                    class_id=str(row['class_id']),
                    first_name=str(row['first_name']),
                    last_name=str(row['last_name']),
                    parent_email=str(row['parent_email']),
                    parent_phone=str(row['parent_phone'])
                )
                db.add(new_student)
                created_count += 1

            except Exception as e:
                errors.append(f"Error processing row {row['roll_no']}: {str(e)}")

        db.commit()
        return {
            "message": f"Successfully imported {created_count} students.",
            "errors": errors
        }

    except Exception as e:
        print(f"Error in import_students_excel: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to process file: {str(e)}")
