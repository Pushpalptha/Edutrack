from pydantic import BaseModel
from typing import Optional, List
import datetime


# -----------------------------
# SIGNUP SCHEMA
# -----------------------------
class SignupSchema(BaseModel):
    name: str                # required for all
    email: str               # required for all
    password: Optional[str] = "" # Handled by Clerk for social/clerk users
    role: str                # admin / parent / student / teacher

    # Role-specific required fields:
    student_id: Optional[str] = None
    teacher_id: Optional[str] = None
    parent_id: Optional[str] = None


# -----------------------------
# LOGIN SCHEMA
# -----------------------------
class LoginSchema(BaseModel):
    id: str        # Email for Parent/Admin, Student ID / Teacher ID for others
    password: str
    role: Optional[str] = None


# -----------------------------
# OPTIONAL TOKEN RESPONSE
# -----------------------------
class TokenResponse(BaseModel):
    access_token: str
    token_type: str


# -----------------------------
# PASSWORD RESET SCHEMA
# -----------------------------
class ResetPasswordSchema(BaseModel):
    email: str
    new_password: str


# -----------------------------
# CLERK SYNC SCHEMA
# -----------------------------
class ClerkSyncSchema(BaseModel):
    email: str
    name: str
    role: Optional[str] = "Parent" 


# -----------------------------
# OTP SCHEMAS
# -----------------------------
class OTPSendSchema(BaseModel):
    email: str

class OTPVerifySchema(BaseModel):
    email: str
    otp_code: str

class ResolveIDSchema(BaseModel):
    id: str


class CalendarEventSchema(BaseModel):
    title: str
    start: str
    end: str


class ClassScheduleSchema(BaseModel):
    day: str
    startTime: str
    endTime: str
    subject: str
    class_name: str
    room: str
    type: str
    student_id: Optional[str] = None


# -----------------------------
# PAYMENT SCHEMAS
# -----------------------------
class PaymentBase(BaseModel):
    description: str
    amount: int
    dueDate: str # Keeping case from original file for compatibility
    status: str
    student_id: str
    student_name: Optional[str] = None
    invoice_number: Optional[str] = None
    payment_date: Optional[str] = None
    receipt_url: Optional[str] = None

class PaymentCreate(PaymentBase):
    due_date: Optional[str] = None # Alias for dueDate in some contexts if needed, or unify

class PaymentUpdate(BaseModel):
    status: Optional[str] = None
    payment_date: Optional[str] = None
    receipt_url: Optional[str] = None

class PaymentSchema(PaymentBase): # For response
    id: int
    class Config:
        from_attributes = True

# Alias for compatibility if needed (Original file had class PaymentSchema)
Payment = PaymentSchema


# -----------------------------
# FEEDBACK SCHEMAS
# -----------------------------
class FeedbackBase(BaseModel):
    feedback_type: str
    message: str
    description: str
    role: str
    attachment_url: Optional[str] = None
    user_id: Optional[str] = None

class FeedbackCreate(FeedbackBase):
    pass

class FeedbackSchema(FeedbackBase):
    id: int
    created_at: Optional[str] = None
    class Config:
        from_attributes = True

# Alias
Feedback = FeedbackSchema


class FeedbackUpdateStatus(BaseModel):
    status: str


class ReplyBase(BaseModel):
    message: str
    role: str


class ReplyCreate(ReplyBase):
    pass


class Reply(ReplyBase):
    id: int
    feedback_id: int
    created_at: str

    class Config:
        from_attributes = True


# -----------------------------
# STUDENT FEE SCHEMAS
# -----------------------------
class StudentFeeBase(BaseModel):
    id: str
    student_id: str
    type: str
    amount: str
    dueDate: str
    status: str
    description: str
    invoice_id: Optional[str] = None

class StudentFee(StudentFeeBase):
    class Config:
        from_attributes = True

class VerifyPaymentRequest(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str
    fee_id: Optional[str] = None

class FeePaymentRequest(BaseModel):
    fee_id: str


# -----------------------------
# ATTENDANCE SCHEMAS
# -----------------------------
class AttendanceBase(BaseModel):
    student_id: str
    status: str
    date: str
    time: str

class AttendanceCreate(AttendanceBase):
    class_name: str
    section: str

class Attendance(AttendanceCreate):
    id: int
    out_time: Optional[str] = None

    class Config:
        from_attributes = True

class AttendanceSessionStart(BaseModel):
    class_id: str
    subject_id: str

class AttendanceScan(BaseModel):
    student_id: str

class AttendanceMark(BaseModel):
    student_id: str
    status: str

class AttendanceEnd(BaseModel):
    session_id: str

class AttendanceNotify(BaseModel):
    session_id: str


# -----------------------------
# ASSIGNMENT SCHEMAS
# -----------------------------
class AssignmentBase(BaseModel):
    title: str
    description: Optional[str] = None
    subject: str
    class_name: Optional[str] = None
    teacher_name: Optional[str] = None
    deadline: str
    status: Optional[str] = "pending"
    student_id: Optional[str] = None # Optional for teacher creation
    total_marks: Optional[str] = None
    teacher_id: Optional[str] = None

class AssignmentCreate(AssignmentBase):
    pass

class AssignmentUpdate(BaseModel):
    status: Optional[str] = None
    grade: Optional[str] = None
    feedback: Optional[str] = None

class Assignment(AssignmentBase):
    id: int
    grade: Optional[str] = None
    feedback: Optional[str] = None
    file_path: Optional[str] = None
    class Config:
        from_attributes = True

# -----------------------------
# CLASS SCHEMAS
# -----------------------------
class ClassBase(BaseModel):
    name: str
    section: str
    subject: str
    students: int = 0
    schedule: str
    upcoming: str
    color_from: str
    color_to: str

class ClassCreate(ClassBase):
    pass

class ClassSchema(ClassBase):
    id: int
    class Config:
        from_attributes = True

Class = ClassSchema


# -----------------------------
# LEAVE & SUBSTITUTION SCHEMAS
# -----------------------------
class LeaveRequestCreate(BaseModel):
    teacher_id: int
    leave_date: str
    reason: str


class LeaveRequestSchema(LeaveRequestCreate):
    id: int
    status: str
    created_at: str

    class Config:
        from_attributes = True


class SubstitutionLogSchema(BaseModel):
    id: int
    original_teacher_id: int
    substitute_teacher_id: int
    date: str
    period: int
    reason: str
    created_at: str

    class Config:
        from_attributes = True


class SubstitutionNotificationSchema(BaseModel):
    id: int
    recipient_email: str
    message: str
    created_at: str

    class Config:
        from_attributes = True


# -----------------------------
# STUDENT LEAVE SCHEMAS
# -----------------------------
class StudentLeaveRequestBase(BaseModel):
    start_date: str
    end_date: str
    reason: str
    leave_type: str

class StudentLeaveRequestCreate(StudentLeaveRequestBase):
    student_id: str

class StudentLeaveRequestSchema(StudentLeaveRequestBase):
    id: int
    student_id: str
    status: str
    created_at: datetime.datetime

    class Config:
        from_attributes = True

StudentLeaveRequestSchema.model_rebuild()


# -----------------------------
# NOTIFICATION SCHEMAS
# -----------------------------
class NotificationBase(BaseModel):
    title: str
    message: str
    type: str = "info"
    is_read: bool = False
    created_at: Optional[datetime.datetime] = None

class NotificationSchema(NotificationBase):
    id: int
    user_id: int

    class Config:
        from_attributes = True

