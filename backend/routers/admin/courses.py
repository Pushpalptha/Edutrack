from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from database import get_db
from models import Course, Teacher, User, UserRole
from auth_utils import get_current_active_user
import os
import shutil
import PyPDF2
from pydantic import BaseModel

router = APIRouter(prefix="/admin/courses", tags=["Admin Courses"])

class AnalysisRequest(BaseModel):
    daily_hours: float
    break_minutes: int
    professional_needs: str

UPLOAD_DIR = "uploads"
PDF_DIR = os.path.join(UPLOAD_DIR, "pdfs")
VIDEO_DIR = os.path.join(UPLOAD_DIR, "videos")

os.makedirs(PDF_DIR, exist_ok=True)
os.makedirs(VIDEO_DIR, exist_ok=True)

def file_url(path: Optional[str]):
    if not path:
        return None
    return path.replace('\\', '/')

@router.get("/", response_model=List[dict])
async def read_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    courses = db.query(Course).all()
    
    # Normalize paths for response
    results = []
    for c in courses:
        results.append({
            "id": c.id,
            "name": c.name,
            "code": c.code,
            "instructor": c.instructor,
            "class_type": c.class_type,
            "hours_per_week": c.hours_per_week,
            "material_pdf_path": file_url(c.material_pdf_path),
            "course_video_path": file_url(c.course_video_path)
        })
        
    return results

@router.post("/", response_model=dict)
async def create_course(
    name: str = Form(...),
    code: str = Form(...),
    instructor: Optional[str] = Form(None),
    class_type: str = Form("COMPULSORY"),
    hours_per_week: str = Form(...),
    teacher_id: Optional[str] = Form(None),
    material_pdf: UploadFile = File(None),
    course_video: UploadFile = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    pdf_path = None
    video_path = None

    if material_pdf:
        pdf_path = os.path.join(PDF_DIR, material_pdf.filename)
        with open(pdf_path, "wb") as buffer:
            shutil.copyfileobj(material_pdf.file, buffer)

    if course_video:
        video_path = os.path.join(VIDEO_DIR, course_video.filename)
        with open(video_path, "wb") as buffer:
            shutil.copyfileobj(course_video.file, buffer)

    new_course = Course(
        name=name,
        code=code,
        instructor=instructor,
        class_type=class_type,
        hours_per_week=hours_per_week,
        material_pdf_path=pdf_path,
        course_video_path=video_path
    )

    db.add(new_course)
    db.commit()
    db.refresh(new_course)
    
    return {
        "id": new_course.id,
        "name": new_course.name,
        "code": new_course.code,
        "instructor": new_course.instructor,
        "class_type": new_course.class_type,
        "hours_per_week": new_course.hours_per_week,
        "material_pdf_path": file_url(new_course.material_pdf_path),
        "course_video_path": file_url(new_course.course_video_path)
    }

@router.put("/{course_id}", response_model=dict)
async def update_course(
    course_id: int,
    name: str = Form(...),
    code: str = Form(...),
    instructor: Optional[str] = Form(None),
    class_type: str = Form("COMPULSORY"),
    hours_per_week: str = Form(...),
    teacher_id: Optional[str] = Form(None),
    material_pdf: UploadFile = File(None),
    course_video: UploadFile = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    course.name = name
    course.code = code
    course.instructor = instructor
    course.class_type = class_type
    course.hours_per_week = hours_per_week

    if material_pdf:
        if course.material_pdf_path and os.path.exists(course.material_pdf_path):
            os.remove(course.material_pdf_path)
        pdf_path = os.path.join(PDF_DIR, material_pdf.filename)
        with open(pdf_path, "wb") as buffer:
            shutil.copyfileobj(material_pdf.file, buffer)
        course.material_pdf_path = pdf_path

    if course_video:
        if course.course_video_path and os.path.exists(course.course_video_path):
            os.remove(course.course_video_path)
        video_path = os.path.join(VIDEO_DIR, course_video.filename)
        with open(video_path, "wb") as buffer:
            shutil.copyfileobj(course_video.file, buffer)
        course.course_video_path = video_path

    db.add(course)
    db.commit()
    db.refresh(course)
    
    return {
        "id": course.id,
        "name": course.name,
        "code": course.code,
        "instructor": course.instructor,
        "class_type": course.class_type,
        "hours_per_week": course.hours_per_week,
        "material_pdf_path": file_url(course.material_pdf_path),
        "course_video_path": file_url(course.course_video_path)
    }

@router.delete("/{course_id}")
async def delete_course(
    course_id: int, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    if course.material_pdf_path and os.path.exists(course.material_pdf_path):
        os.remove(course.material_pdf_path)
    if course.course_video_path and os.path.exists(course.course_video_path):
        os.remove(course.course_video_path)

    db.delete(course)
    db.commit()
    return {"message": "Course deleted"}

@router.post("/{course_id}/analyze")
def analyze_course(
    course_id: int, 
    request: AnalysisRequest, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    if not course.material_pdf_path or not os.path.exists(course.material_pdf_path):
        try:
            h_per_w = float(course.hours_per_week)
        except:
            h_per_w = 2.0
        fallback_hours = h_per_w * 4
        effective_daily_hours = request.daily_hours - (request.break_minutes / 60)
        days_needed = fallback_hours / max(effective_daily_hours, 0.5)
        
        return {
            "word_count": 0,
            "estimated_total_hours": fallback_hours,
            "priority_score": "Medium",
            "days_to_complete": round(days_needed, 1),
            "weekly_slots_needed": round(days_needed, 0),
            "message": "No PDF found. Defaulting to base estimation."
        }

    try:
        reader = PyPDF2.PdfReader(course.material_pdf_path)
        text = ""
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + " "
        
        word_count = len(text.split())
        base_hours = word_count / 4000  # Conservative estimate
        
        analysis_message = None
        if base_hours == 0:
            base_hours = 5
            analysis_message = "Scanned/Image PDF detected. Using estimation."
        
        priority = "Medium"
        if "machine learning" in text.lower() or "ai" in text.lower():
            priority = "High (Trending Skill)"
        
        if request.professional_needs.lower() in text.lower():
            priority = "Critical (Matches Needs)"

        effective_daily_hours = request.daily_hours - (request.break_minutes / 60)
        days_needed = base_hours / max(effective_daily_hours, 0.5)

        if days_needed < 1:
            timeline_text = "Less than a day needed"
            schedule_goal_text = "Finish today"
            weekly_slots = 1
        else:
            timeline_text = f"{round(days_needed, 1)} days needed"
            schedule_goal_text = f"Finish in ~{round(days_needed, 0)} days"
            weekly_slots = round(days_needed, 0)

        return {
            "word_count": word_count,
            "estimated_total_hours": round(base_hours, 1),
            "priority_score": priority,
            "days_to_complete": round(days_needed, 1),
            "weekly_slots_needed": weekly_slots,
            "timeline_text": timeline_text,
            "schedule_goal_text": schedule_goal_text,
            "message": analysis_message
        }
    except Exception as e:
        return {"error": f"Failed to analyze PDF: {str(e)}"}

@router.delete("/{course_id}/delete-pdf")
def delete_pdf(
    course_id: int, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    if course.material_pdf_path and os.path.exists(course.material_pdf_path):
        os.remove(course.material_pdf_path)

    course.material_pdf_path = None
    db.add(course)
    db.commit()
    return {"message": "PDF deleted"}

@router.delete("/{course_id}/delete-video")
def delete_video(
    course_id: int, 
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    if course.course_video_path and os.path.exists(course.course_video_path):
        os.remove(course.course_video_path)

    course.course_video_path = None
    db.add(course)
    db.commit()
    return {"message": "Video deleted"}
