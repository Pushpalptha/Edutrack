from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from sqlalchemy.orm import Session
from database import get_db
from models import Course
import os
import shutil
import PyPDF2
from pydantic import BaseModel
from datetime import datetime
import models

router = APIRouter(prefix="/courses", tags=["Courses"])

class AnalysisRequest(BaseModel):
    daily_hours: float
    break_minutes: int
    professional_needs: str

# ... existing code ...

@router.post("/{course_id}/analyze")
def analyze_course(course_id: int, request: AnalysisRequest, db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    
    clean_path = course.material_pdf_path.lstrip('/') if course.material_pdf_path else ""
    # Handle Windows backslashes if mixed
    clean_path = clean_path.replace('\\', '/')
    
    if not course.material_pdf_path or not os.path.exists(clean_path):
        # Fallback calculation
        fallback_hours = 10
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

    # Extract text from PDF
    try:
        reader = PyPDF2.PdfReader(clean_path)
        text = ""
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + " "
        
        # Heuristic Analysis
        word_count = len(text.split())

        # Assume 150 words per minute reading/study speed for technical content
        # 9000 words per hour. 
        # Plus 50% buffer for "Real world professional needs" complexity
        base_hours = word_count / 4000  # Conservative estimate
        
        analysis_message = None
        if base_hours == 0:
            base_hours = 5
            analysis_message = "Scanned/Image PDF detected. Using estimation."
        
        # Priority Logic (Mock AI)
        priority = "Medium"
        if "machine learning" in text.lower() or "ai" in text.lower():
            priority = "High (Trending Skill)"
        
        if request.professional_needs.lower() in text.lower():
            priority = "Critical (Matches Needs)"

        # Scheduling
        effective_daily_hours = request.daily_hours - (request.break_minutes / 60)
        days_needed = base_hours / max(effective_daily_hours, 0.5)

        if days_needed < 1:
            timeline_text = "Less than a day needed"
            schedule_goal_text = "Finish today"
            weekly_slots = 1 # Minimum 1 slot
        else:
            timeline_text = f"{round(days_needed, 1)} days needed"
            schedule_goal_text = f"Finish in ~{round(days_needed, 0)} days"
            weekly_slots = round(days_needed, 0)

        return {
            "word_count": word_count,
            "estimated_total_hours": round(base_hours, 1),
            "priority_score": priority,
            "days_to_complete": round(days_needed, 1), # Keep for raw data if needed
            "weekly_slots_needed": weekly_slots,
            "timeline_text": timeline_text,
            "schedule_goal_text": schedule_goal_text,
            "message": analysis_message
        }



    except Exception as e:
        print(f"Analysis failed: {e}")
        return {"error": f"Failed to analyze PDF: {str(e)}"}

UPLOAD_DIR = "uploads"
PDF_DIR = f"{UPLOAD_DIR}/pdfs"
VIDEO_DIR = f"{UPLOAD_DIR}/videos"

os.makedirs(PDF_DIR, exist_ok=True)
os.makedirs(VIDEO_DIR, exist_ok=True)


def file_url(path: str):
    if not path:
        return None
    return path.replace('\\', '/')


# -------------------------
# GET ALL COURSES
# -------------------------
@router.get("/")
def get_courses(db: Session = Depends(get_db)):
    courses = db.query(Course).all()

    for c in courses:
        c.material_pdf_path = file_url(c.material_pdf_path)
        c.course_video_path = file_url(c.course_video_path)

    return courses


# -------------------------
# CREATE COURSE
# -------------------------
@router.post("/")
async def create_course(
    name: str = Form(...),
    code: str = Form(...),
    instructor: str = Form(...),
    class_type: str = Form(...),
    hours_per_week: str = Form(...),
    material_pdf: UploadFile = File(None),
    course_video: UploadFile = File(None),
    db: Session = Depends(get_db)
):
    pdf_path = None
    video_path = None

    if material_pdf:
        pdf_path = f"{PDF_DIR}/{material_pdf.filename}"
        with open(pdf_path, "wb") as buffer:
            shutil.copyfileobj(material_pdf.file, buffer)

    if course_video:
        video_path = f"{VIDEO_DIR}/{course_video.filename}"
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

    new_course.material_pdf_path = file_url(new_course.material_pdf_path)
    new_course.course_video_path = file_url(new_course.course_video_path)

    new_course.material_pdf_path = file_url(new_course.material_pdf_path)
    new_course.course_video_path = file_url(new_course.course_video_path)

    # --- NOTIFICATION LOGIC ---
    if material_pdf or course_video:
        try:
            material_type = "PDF" if material_pdf else "Video"
            if material_pdf and course_video:
                material_type = "PDF and Video"

            # Find students in this class type
            target_students = db.query(models.User).join(models.StudentModel, models.User.student_id == models.StudentModel.roll_no)\
                .filter(models.StudentModel.class_name == class_type).all()
            
            # Fallback
            if not target_students:
                 student_profiles = db.query(models.StudentModel).filter(models.StudentModel.class_name == class_type).all()
                 roll_nos = [p.roll_no for p in student_profiles]
                 target_students = db.query(models.User).filter(models.User.student_id.in_(roll_nos)).all()

            from utils.notifications import create_notification
            
            for user in target_students:
                await create_notification(
                    db=db,
                    user_id=user.id,
                    title="New Course Material",
                    message=f"New {material_type} added for course '{name}' ({code}).",
                    notification_type="info"
                )



        except Exception as e:
            print(f"Failed to send course notifications: {e}")

    return new_course


# -------------------------
# UPDATE COURSE
# -------------------------
@router.put("/{course_id}")
async def update_course(
    course_id: int,
    name: str = Form(...),
    code: str = Form(...),
    instructor: str = Form(...),
    class_type: str = Form(...),
    hours_per_week: str = Form(...),
    material_pdf: UploadFile = File(None),
    course_video: UploadFile = File(None),
    db: Session = Depends(get_db)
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

        new_pdf_path = f"{PDF_DIR}/{material_pdf.filename}"
        with open(new_pdf_path, "wb") as buffer:
            shutil.copyfileobj(material_pdf.file, buffer)

        course.material_pdf_path = new_pdf_path

    if course_video:
        if course.course_video_path and os.path.exists(course.course_video_path):
            os.remove(course.course_video_path)

        new_video_path = f"{VIDEO_DIR}/{course_video.filename}"
        with open(new_video_path, "wb") as buffer:
            shutil.copyfileobj(course_video.file, buffer)

        course.course_video_path = new_video_path

    db.commit()
    db.refresh(course)

    course.material_pdf_path = file_url(course.material_pdf_path)
    course.course_video_path = file_url(course.course_video_path)

    return course


# -------------------------
# DELETE COURSE
# -------------------------
@router.delete("/{course_id}")
def delete_course(course_id: int, db: Session = Depends(get_db)):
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


# -------------------------
# DELETE ONLY PDF
# -------------------------
@router.delete("/{course_id}/delete-pdf")
def delete_pdf(course_id: int, db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == course_id).first()

    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    if course.material_pdf_path and os.path.exists(course.material_pdf_path):
        os.remove(course.material_pdf_path)

    course.material_pdf_path = None
    db.commit()

    return {"message": "PDF deleted"}


# -------------------------
# DELETE ONLY VIDEO
# -------------------------
@router.delete("/{course_id}/delete-video")
def delete_video(course_id: int, db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == course_id).first()

    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    if course.course_video_path and os.path.exists(course.course_video_path):
        os.remove(course.course_video_path)

    course.course_video_path = None
    db.commit()

    return {"message": "Video deleted"}
