from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, Float, DateTime, Text
from sqlalchemy.orm import relationship
from database import Base
import datetime

class UserRole:
    ADMIN = "admin"
    TEACHER = "teacher"
    STUDENT = "student"
    PARENT = "parent"

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    full_name = Column(String, nullable=True) # Compatibility alias
    email = Column(String, unique=True, nullable=True)
    password = Column(String, nullable=True)
    hashed_password = Column(String, nullable=True) # Compatibility alias
    role = Column(String)
    login_id = Column(String, unique=True)
    student_id = Column(String, unique=True, nullable=True)
    teacher_id = Column(String, unique=True, nullable=True)
    is_active = Column(Boolean, default=True)
    parent_id = Column(String, index=True, nullable=True) # For student users, links to parent


class OTPVerification(Base):
    __tablename__ = "otp_verifications"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, index=True)
    otp_code = Column(String)
    expires_at = Column(Integer)  # Unix timestamp


class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String)
    start = Column(String)
    end = Column(String)


class ClassSchedule(Base):
    __tablename__ = "class_schedules"

    id = Column(Integer, primary_key=True, index=True)
    day = Column(String)
    startTime = Column(String)
    endTime = Column(String)
    subject = Column(String)
    class_name = Column(String)
    room = Column(String)
    type = Column(String)
    student_id = Column(String, nullable=True)


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    description = Column(String)
    amount = Column(Integer)
    dueDate = Column(String)
    status = Column(String) # paid, pending, overdue
    student_id = Column(String)
    student_name = Column(String, nullable=True)
    invoice_number = Column(String, nullable=True)
    payment_date = Column(String, nullable=True)
    receipt_url = Column(String, nullable=True)


class Feedback(Base):
    __tablename__ = "feedbacks"

    id = Column(Integer, primary_key=True, index=True)
    feedback_type = Column(String)
    message = Column(String)
    description = Column(String)
    role = Column(String)
    attachment_url = Column(String, nullable=True)
    user_id = Column(String, nullable=True)
    status = Column(String, default="Open")
    sentiment_score = Column(Float, nullable=True)
    is_urgent = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

class Assignment(Base):
    __tablename__ = "assignments"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String)
    description = Column(String, nullable=True)
    subject = Column(String)
    class_name = Column(String, nullable=True) # e.g. "10A"
    teacher_name = Column(String, nullable=True)
    deadline = Column(String) # ISO date string
    status = Column(String, default="pending") # pending, submitted, graded, late
    grade = Column(String, nullable=True)
    total_marks = Column(String, nullable=True)
    feedback = Column(String, nullable=True)
    file_path = Column(String, nullable=True)
    student_id = Column(String, index=True) # ID of student this is assigned to
    teacher_id = Column(String, index=True, nullable=True)
    
    
class Holiday(Base):
    __tablename__ = "holidays"

    id = Column(Integer, primary_key=True, index=True)
    date = Column(String)
    name = Column(String)
    description = Column(String, nullable=True)

class AcademicSettings(Base):
    __tablename__ = "academic_settings"

    id = Column(Integer, primary_key=True, index=True)
    start_time = Column(String, default="09:00")
    end_time = Column(String, default="16:00")
    slot_duration = Column(Integer, default=45)


class StudentFee(Base):
    __tablename__ = "student_fees"

    id = Column(String, primary_key=True)
    student_id = Column(String, index=True)
    type = Column(String)
    amount = Column(String)
    due_date = Column(String)
    status = Column(String) # Pending, Paid
    description = Column(String)
    invoice_id = Column(String, nullable=True)


class Course(Base):
    __tablename__ = "courses"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    code = Column(String)
    instructor = Column(String)
    class_type = Column(String)
    hours_per_week = Column(String)
    material_pdf_path = Column(String, nullable=True)
    course_video_path = Column(String, nullable=True)


class Reply(Base):
    __tablename__ = "replies"

    id = Column(Integer, primary_key=True, index=True)
    feedback_id = Column(Integer, ForeignKey("feedbacks.id"), index=True)
    message = Column(String)
    sender_role = Column(String)  # Changed from 'role' to match frontend usage
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class StudentModel(Base):
    __tablename__ = "teacher_students"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    roll_no = Column(String, unique=True, index=True)
    class_name = Column(String)
    section = Column(String)
    parent_id = Column(String, nullable=True)


class AttendanceModel(Base):
    __tablename__ = "attendance"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, index=True)
    class_name = Column(String)
    section = Column(String)
    date = Column(String)
    time = Column(String)
    out_time = Column(String, nullable=True)
    status = Column(String) # present, absent, late


class ClassModel(Base):
    __tablename__ = "classes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    section = Column(String)
    subject = Column(String)
    students = Column(Integer, default=0)
    schedule = Column(String)
    upcoming = Column(String)
    color_from = Column(String)
    color_to = Column(String)


class LeaveRequest(Base):
    __tablename__ = "leave_requests"

    id = Column(Integer, primary_key=True, index=True)
    teacher_id = Column(Integer, index=True)
    leave_date = Column(String)
    reason = Column(String)
    status = Column(String, default="pending") # pending, approved, rejected
    created_at = Column(String)


class SubstitutionLog(Base):
    __tablename__ = "substitution_logs"

    id = Column(Integer, primary_key=True, index=True)
    original_teacher_id = Column(Integer, ForeignKey("users.id"))
    substitute_teacher_id = Column(Integer, ForeignKey("users.id"))
    date = Column(DateTime)
    period = Column(Integer)
    reason = Column(String)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)


class SubstitutionNotification(Base):
    __tablename__ = "substitution_notifications"

    id = Column(Integer, primary_key=True, index=True)
    recipient_email = Column(String, index=True)
    message = Column(String)
    created_at = Column(String)

class TeacherLeave(Base):
    __tablename__ = "teacher_leaves"
    id = Column(Integer, primary_key=True, index=True)
    teacher_id = Column(Integer, ForeignKey("users.id"))
    leave_date = Column(DateTime)
    reason = Column(String, nullable=True)
    status = Column(String, default="Approved") # Usually auto-approved in this mock context

class Notification(Base):
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    title = Column(String)
    message = Column(Text)
    type = Column(String, default="info") # info, alert, success
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

# --- Admin Specific Models ---

class Teacher(Base):
    __tablename__ = "teachers_profile"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    subject_specialization = Column(String)
    full_name = Column(String, nullable=True) # Cache for easier joins if needed
    
    # Relationships
    user = relationship("User", backref="teacher_profile")

class Student(Base):
    __tablename__ = "students_profile"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    roll_no = Column(String, unique=True, index=True)
    class_id = Column(String)
    first_name = Column(String)
    last_name = Column(String)
    parent_email = Column(String, nullable=True)
    parent_phone = Column(String, nullable=True)

    # Relationship
    user = relationship("User", backref="student_profile")

class ClassSession(Base):
    __tablename__ = "class_sessions"
    id = Column(Integer, primary_key=True, index=True)
    class_id = Column(Integer)
    subject_id = Column(Integer)
    teacher_id = Column(Integer)
    start_time = Column(DateTime, default=datetime.datetime.utcnow)
    end_time = Column(DateTime, nullable=True)

class AttendanceRecord(Base):
    __tablename__ = "attendance_records"
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("class_sessions.id"))
    student_id = Column(Integer, ForeignKey("users.id"))
    status = Column(String) # present, absent, late
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)

class ScheduleSettings(Base):
    __tablename__ = "schedule_settings"
    id = Column(Integer, primary_key=True, index=True)
    start_time = Column(String)
    end_time = Column(String)
    slot_duration = Column(Integer)

class Timetable(Base):
    __tablename__ = "timetable"
    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime)
    period = Column(Integer)
    teacher = Column(String)
    subject = Column(String)
    start_time = Column(String)
    end_time = Column(String)

class Attachment(Base):
    __tablename__ = "feedback_attachments"
    id = Column(Integer, primary_key=True, index=True)
    feedback_id = Column(Integer, ForeignKey("feedbacks.id"))
    file_url = Column(String)
    file_type = Column(String)

# --- Relationships for Feedback ---
Feedback.replies = relationship("Reply", backref="feedback", cascade="all, delete-orphan")
Feedback.attachments = relationship("Attachment", backref="feedback", cascade="all, delete-orphan")

class StudentLeaveRequest(Base):
    __tablename__ = "student_leave_requests"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    student_id = Column(String, index=True)
    start_date = Column(String)
    end_date = Column(String)
    reason = Column(String)
    leave_type = Column(String) # casual, medical, etc.
    status = Column(String, default="pending") # pending, approved, rejected
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
