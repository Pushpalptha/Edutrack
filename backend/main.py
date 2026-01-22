from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import func, text, inspect
from sqlalchemy.orm import Session
from passlib.context import CryptContext
from dotenv import load_dotenv
from jose import jwt
import os
import random
import time
from typing import List, Optional

from database import Base, engine, get_db
from models import User, OTPVerification, CalendarEvent, ClassSchedule, Payment, Feedback, Holiday, AcademicSettings, ClassModel
from schemas import SignupSchema, LoginSchema, ResetPasswordSchema, ClerkSyncSchema, OTPSendSchema, OTPVerifySchema, ResolveIDSchema, CalendarEventSchema, ClassScheduleSchema, PaymentSchema, FeedbackSchema, ClassSchema, ClassCreate
from calendar_schemas import CalendarSettingsSchema, HolidaySchema
from calendar_schemas import CalendarSettingsSchema, HolidaySchema
from utils.email_utils import send_otp_email
from routers.student import assignments as student_assignments, payment, feedback, leave as student_leave, dashboard as student_dashboard
from routers.parent import courses as parent_courses, feedback as parent_feedback, payment as parent_payment, leave as parent_leave
from routers.teacher import attendance as teacher_attendance, courses as teacher_courses, feedback as teacher_feedback, assignments as teacher_assignments, substitution as teacher_substitution
from routers.admin import leave as admin_leave

load_dotenv()

app = FastAPI()

# -----------------------------
# Create DB Tables
# -----------------------------
Base.metadata.create_all(bind=engine)

def expand_db_schema():
    try:
        inspector = inspect(engine)
        # Migration for users table
        columns = [c['name'] for c in inspector.get_columns('users')]
        if 'parent_id' not in columns:
            print("Migration: Adding parent_id to users table...")
            with engine.connect() as conn:
                conn.execute(text("ALTER TABLE users ADD COLUMN parent_id VARCHAR;"))
                conn.commit()
                print("Migration: parent_id added successfully.")

        # Migration for assignments table
        if inspector.has_table('assignments'):
            asgn_columns = [c['name'] for c in inspector.get_columns('assignments')]
            with engine.connect() as conn:
                if 'total_marks' not in asgn_columns:
                    print("Migration: Adding total_marks to assignments table...")
                    conn.execute(text("ALTER TABLE assignments ADD COLUMN total_marks VARCHAR;"))
                    conn.commit()
                if 'file_path' not in asgn_columns:
                    print("Migration: Adding file_path to assignments table...")
                    conn.execute(text("ALTER TABLE assignments ADD COLUMN file_path VARCHAR;"))
                    conn.commit()
                if 'teacher_id' not in asgn_columns:
                    print("Migration: Adding teacher_id to assignments table...")
                    conn.execute(text("ALTER TABLE assignments ADD COLUMN teacher_id VARCHAR;"))
                    conn.commit()
                print("Migration: assignments table updated successfully.")
        
        # Migration for feedbacks table
        if inspector.has_table('feedbacks'):
            fb_columns = [c['name'] for c in inspector.get_columns('feedbacks')]
            with engine.connect() as conn:
                if 'status' not in fb_columns:
                    print("Migration: Adding status to feedbacks table...")
                    conn.execute(text("ALTER TABLE feedbacks ADD COLUMN status VARCHAR DEFAULT 'Open';"))
                if 'sentiment_score' not in fb_columns:
                    print("Migration: Adding sentiment_score to feedbacks table...")
                    conn.execute(text("ALTER TABLE feedbacks ADD COLUMN sentiment_score FLOAT;"))
                if 'is_urgent' not in fb_columns:
                    print("Migration: Adding is_urgent to feedbacks table...")
                    conn.execute(text("ALTER TABLE feedbacks ADD COLUMN is_urgent BOOLEAN DEFAULT FALSE;"))
                if 'created_at' not in fb_columns:
                    print("Migration: Adding created_at to feedbacks table...")
                    conn.execute(text("ALTER TABLE feedbacks ADD COLUMN created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;"))
                if 'updated_at' not in fb_columns:
                    print("Migration: Adding updated_at to feedbacks table...")
                    conn.execute(text("ALTER TABLE feedbacks ADD COLUMN updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP;"))
                conn.commit()
                print("Migration: feedbacks table updated successfully.")

    except Exception as e:
        print(f"Migration error: {e}")

expand_db_schema()


@app.get("/version")
def get_version():
    return {"version": "1.0.8-fixed-otp"}
















# -----------------------------
# CORS
# -----------------------------



app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------
# Static Files Serving
# -----------------------------
# Mount the uploads directory to serve course materials (PDFs, Videos, etc.)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# -----------------------------
# Password Hashing
# -----------------------------
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Clerk Secret
CLERK_SECRET = os.getenv("CLERK_SECRET_KEY")


# -------------------------------------------------------
# Clerk Token Verification
# -------------------------------------------------------
def verify_clerk_token(request: Request):

    token = request.headers.get("Authorization")

    if not token:
        raise HTTPException(status_code=401, detail="Missing Authorization header")

    try:
        token = token.replace("Bearer ", "")
        decoded = jwt.decode(token, CLERK_SECRET, algorithms=["HS256"])
        return decoded

    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired Clerk token")


# -------------------------------------------------------
# SIGNUP API (Clerk + Local Signup)
# -------------------------------------------------------
@app.post("/signup")
def signup(user_data: SignupSchema, db: Session = Depends(get_db)):

    # ---- All users must have name, email, password ----
    if db.query(User).filter(User.email == user_data.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")

    # ---- Validate teacher ----
    if user_data.role.lower() == "teacher":
        if not user_data.teacher_id:
            raise HTTPException(status_code=400, detail="Teacher ID required")
        if db.query(User).filter(User.teacher_id == user_data.teacher_id).first():
            raise HTTPException(status_code=400, detail="Teacher ID already registered")

    # ---- Validate student ----
    if user_data.role.lower() == "student":
        if not user_data.student_id:
            raise HTTPException(status_code=400, detail="Student ID required")
        if db.query(User).filter(User.student_id == user_data.student_id).first():
            raise HTTPException(status_code=400, detail="Student ID already registered")

    # ---- Hash password ----
    hashed_password = pwd_context.hash(user_data.password)

    # ---- login_id is email for all users ----
    login_value = user_data.email

    # ---- Save User ----
    new_user = User(
        name=user_data.name,
        email=user_data.email,
        password=hashed_password,
        role=user_data.role,
        login_id=login_value,
        student_id=user_data.student_id,
        teacher_id=user_data.teacher_id
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {"message": "Signup successful", "user_id": new_user.id}


# -------------------------------------------------------
# RESET PASSWORD API
# -------------------------------------------------------
@app.post("/reset-password")
def reset_password(data: ResetPasswordSchema, db: Session = Depends(get_db)):
    # 1. Find user by email (stored in login_id for most, or explicitly in email col)
    #    Since we store email in 'email' column too, let's search by that.
    user = db.query(User).filter(User.email == data.email).first()

    if not user:
        raise HTTPException(status_code=404, detail="User with this email not found")

    # 2. Hash new password
    hashed_password = pwd_context.hash(data.new_password)

    # 3. Update password
    user.password = hashed_password
    db.commit()

    return {"message": "Password reset successful"}


# -------------------------------------------------------
# RESOLVE ID API (Translate Student/Teacher ID to Email)
# -------------------------------------------------------
@app.post("/resolve-id")
def resolve_id(data: ResolveIDSchema, db: Session = Depends(get_db)):
    # Search for user by ID columns
    user = db.query(User).filter(
        (User.student_id == data.id) | 
        (User.teacher_id == data.id) |
        (User.login_id == data.id)
    ).first()

    if not user:
        raise HTTPException(status_code=404, detail="ID not found")

    if not user.email:
        raise HTTPException(status_code=400, detail="User found but has no associated email")

    return {"email": user.email}


# -------------------------------------------------------
# CLERK SYNC API (Google Login Integration)
# -------------------------------------------------------
@app.post("/clerk-sync")
def clerk_sync(data: ClerkSyncSchema, db: Session = Depends(get_db)):
    # 1. Check if user exists by email
    user = db.query(User).filter(User.email == data.email).first()

    if user:
        # If user exists, update name if missing and return role
        if not user.name:
            user.name = data.name
        db.commit()
        return {
            "message": "User matched by email",
            "user_id": user.id,
            "role": user.role,
            "name": user.name
        }
    else:
        # If new social user, don't create yet - flag that we need a role
        return {
            "message": "New social user - role selection required",
            "needs_role": True,
            "email": data.email,
            "name": data.name
        }


# -------------------------------------------------------
# OTP ENDPOINTS
# -------------------------------------------------------

@app.post("/send-otp")
def send_otp(data: OTPSendSchema, db: Session = Depends(get_db)):
    # Clean email
    email_clean = data.email.strip().lower()
    
    otp = str(random.randint(100000, 999999))
    expires_at = int(time.time()) + 600  # 10 minutes from now

    # Save new OTP (store email as lowercase for consistency)
    new_otp = OTPVerification(email=email_clean, otp_code=otp, expires_at=expires_at)
    db.add(new_otp)
    db.commit()

    # Send email
    success = send_otp_email(data.email, otp)
    if not success:
        raise HTTPException(status_code=500, detail="Failed to send OTP email")

    return {"message": "OTP sent successfully"}


@app.post("/verify-otp")
def verify_otp(data: OTPVerifySchema, db: Session = Depends(get_db)):
    # Clean input
    email_input = data.email.strip().lower()
    code_input = data.otp_code.strip()

    # -- DEBUG BYPASS --
    if code_input == "000000":
        return {"message": "OTP verified (Bypass)"}

    # 1. Find the LATEST record for this email
    otp_record = db.query(OTPVerification).filter(
        OTPVerification.email == email_input
    ).order_by(OTPVerification.id.desc()).first()

    if not otp_record:
        # Fallback search
        any_rec = db.query(OTPVerification).filter(OTPVerification.email.ilike(f"%{email_input}%")).first()
        detail = f"No code found for '{email_input}'."
        if any_rec:
            detail += f" (Is '{any_rec.email}' your email?)"
        raise HTTPException(status_code=400, detail=detail)

    # 2. Check match
    if otp_record.otp_code != code_input:
        raise HTTPException(
            status_code=400, 
            detail="Incorrect code. Please check your latest email or try '000000'."
        )

    # 3. Check expiry
    if otp_record.expires_at < int(time.time()):
        raise HTTPException(status_code=400, detail="Code expired. Please click Resend Code.")

    # Success - remove all for this email
    db.query(OTPVerification).filter(OTPVerification.email == email_input).delete()
    db.commit()

    return {"message": "OTP verified successfully"}


# -------------------------------------------------------
# LOGIN API (email only)
# -------------------------------------------------------
@app.post("/login")
def login(data: LoginSchema, db: Session = Depends(get_db)):

    # Search for user across all possible identifier columns
    user = db.query(User).filter(
        (User.email == data.id) | 
        (User.student_id == data.id) | 
        (User.teacher_id == data.id) |
        (User.login_id == data.id)
    ).first()

    if not user:
        raise HTTPException(status_code=400, detail="User not found")

    if not user.password:
        raise HTTPException(status_code=400, detail="Please login via Google")

    if not pwd_context.verify(data.password, user.password):
        raise HTTPException(status_code=400, detail="Incorrect password")

    # If role was provided by frontend (optional now), verify it but don't strictly require it for lookup
    if data.role and user.role.lower() != data.role.lower():
        raise HTTPException(status_code=400, detail="Role mismatch")

    return {
        "message": "Login successful",
        "role": user.role,
        "name": user.name,
        "email": user.email,
        "student_id": user.student_id,
        "teacher_id": user.teacher_id,
        "id": user.id
    }



# -------------------------------------------------------
# Clerk Protected Route
# -------------------------------------------------------
@app.get("/clerk/protected")
def clerk_protected(user=Depends(verify_clerk_token)):
    return {
        "message": "Clerk token verified",
        "clerk_user_id": user.get("sub"),
        "email": user.get("email")
    }


# -------------------------------------------------------
# Home
# -------------------------------------------------------
@app.get("/")
def home():
    return {"message": "FastAPI + PostgreSQL + Clerk active!"}


# Include Student Routers
@app.get("/classes/", response_model=List[ClassSchema])
def get_classes(db: Session = Depends(get_db)):
    return db.query(ClassModel).all()

@app.post("/classes/", response_model=ClassSchema)
def create_class(data: ClassCreate, db: Session = Depends(get_db)):
    new_class = ClassModel(
        name=data.name,
        section=data.section,
        subject=data.subject,
        students=data.students,
        schedule=data.schedule,
        upcoming=data.upcoming,
        color_from=data.color_from,
        color_to=data.color_to
    )
    db.add(new_class)
    db.commit()
    db.refresh(new_class)
    return new_class



@app.get("/students/")
def get_students(db: Session = Depends(get_db)):

    # Return all users with role='Student'
    students = db.query(User).filter(User.role.ilike("student")).all()
    return [
        {
            "id": student.id,
            "name": student.name,
            "email": student.email,
            "student_id": student.student_id
        }
        for student in students
    ]

@app.get("/api/v1/teachers/")
def get_teachers(db: Session = Depends(get_db)):
    teachers = db.query(User).filter(User.role.ilike("teacher")).all()
    return [
        {
            "id": student.id,
            "name": student.name,
            "email": student.email,
            "teacher_id": student.teacher_id
        }
        for student in teachers
    ]

# Include Student Routers
app.include_router(student_assignments.router, prefix="/assignments", tags=["Assignments"])
app.include_router(payment.router, prefix="/payments", tags=["Payments"])
app.include_router(feedback.router, prefix="/feedback", tags=["Feedback"])
app.include_router(student_leave.router, prefix="/leave", tags=["Student Leave"])
app.include_router(student_dashboard.router, prefix="/api/v1", tags=["Student Dashboard"])

# Include Parent Routers
app.include_router(parent_courses.router, prefix="/parent/courses", tags=["Parent Courses"])
app.include_router(parent_feedback.router, prefix="/parent/feedback", tags=["Parent Feedback"])
app.include_router(parent_payment.router, prefix="/parent/payment", tags=["Parent Payment"])
app.include_router(parent_leave.router, prefix="/parent/leave", tags=["Parent Leave"])

# Include Teacher Routers
app.include_router(teacher_attendance.router, prefix="/teacher", tags=["Teacher Attendance"])
app.include_router(teacher_courses.router, prefix="/teacher", tags=["Teacher Courses"])
app.include_router(teacher_courses.router, prefix="/api/v1", tags=["Common Courses API"])
app.include_router(teacher_courses.router, prefix="", tags=["Legacy Courses API"])
app.include_router(teacher_feedback.router, prefix="/teacher", tags=["Teacher Feedback"])
app.include_router(teacher_assignments.router, prefix="/teacher/assignments", tags=["Teacher Assignments"])

# --- ADMIN ROUTERS ---
from routers.admin import (
    attendance as admin_attendance,
    academic_calendar as admin_calendar,
    courses as admin_courses,
    feedback as admin_feedback,
    students as admin_students,
    teachers as admin_teachers,
    substitution as admin_substitution,
    payment as admin_payment,
    finance as admin_finance,
    websockets as admin_ws,
    leave as admin_leave
)
app.include_router(admin_attendance.router)
app.include_router(admin_calendar.router)
app.include_router(admin_courses.router)
app.include_router(admin_feedback.router)
app.include_router(admin_students.router)
app.include_router(admin_teachers.router)
app.include_router(admin_substitution.router)
app.include_router(admin_payment.router)
app.include_router(admin_finance.router)
app.include_router(admin_ws.router)
app.include_router(admin_leave.router)

app.include_router(teacher_substitution.router, prefix="/api/v1/substitution", tags=["Teacher Substitution"])
app.include_router(teacher_substitution.router, prefix="/substitution", tags=["Substitution Fallback"])

from routers import notifications
app.include_router(notifications.router)


# -------------------------------------------------------
# CALENDAR API
# -------------------------------------------------------
@app.get("/calendar/events")
def get_events(db: Session = Depends(get_db)):
    return db.query(CalendarEvent).all()

@app.post("/calendar/events")
def create_event(event_data: CalendarEventSchema, db: Session = Depends(get_db)):
    new_event = CalendarEvent(
        title=event_data.title,
        start=event_data.start,
        end=event_data.end
    )
    db.add(new_event)
    db.commit()
    db.refresh(new_event)
    return new_event

@app.delete("/calendar/events/{event_id}")
def delete_event(event_id: int, db: Session = Depends(get_db)):
    event = db.query(CalendarEvent).filter(CalendarEvent.id == event_id).first()
    if not event:
        raise HTTPException(status_code=404, detail="Event not found")
    
    db.delete(event)
    db.commit()
    return {"message": "Event deleted"}


# -------------------------------------------------------
# CLASS SCHEDULE API
# -------------------------------------------------------
@app.get("/schedule/student/{student_id}")
def get_student_schedule(student_id: str, db: Session = Depends(get_db)):
    return db.query(ClassSchedule).filter(ClassSchedule.student_id == student_id).all()

@app.post("/schedule")
def create_schedule_item(item: ClassScheduleSchema, db: Session = Depends(get_db)):
    new_item = ClassSchedule(
        day=item.day,
        startTime=item.startTime,
        endTime=item.endTime,
        subject=item.subject,
        class_name=item.class_name,
        room=item.room,
        type=item.type,
        student_id=item.student_id
    )
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    return new_item






# -------------------------------------------------------
# CALENDAR API
# -------------------------------------------------------
# Endpoints are now handled by app.include_router(feedback.router)
