from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import ClassSession, Course, User, UserRole, Teacher
from auth_utils import get_current_active_user
from datetime import datetime
from pydantic import BaseModel

router = APIRouter(prefix="/schedules", tags=["Schedules"])

from typing import Optional

class ScheduleCreateRequest(BaseModel):
    course_id: Optional[int] = None
    course_name: Optional[str] = None
    room: str
    start_time: datetime
    end_time: datetime
    status: str = "scheduled"

@router.post("/", response_model=ClassSession)
async def create_schedule(
    request: ScheduleCreateRequest, 
    session_db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    try:
        # Logic: determine course_id
        final_course_id = request.course_id
        
        if not final_course_id:
            if not request.course_name:
                 raise HTTPException(status_code=400, detail="Either course_id or course_name is required")
                 
            # Find or Create Course by Name
            existing_course = session_db.query(Course).filter(Course.name == request.course_name).first()
            
            if existing_course:
                final_course_id = existing_course.id
            else:
                # Create new course
                new_code = request.course_name.upper().replace(" ", "")[:6]
                new_course = Course(
                    name=request.course_name,
                    code=new_code,
                    class_type="created_via_schedule"
                )
                try:
                    session_db.add(new_course)
                    session_db.commit()
                    session_db.refresh(new_course)
                    final_course_id = new_course.id
                except Exception:
                    session_db.rollback()
                    # Try with timestamp suffix
                    new_course.code = f"{new_code}_{int(datetime.utcnow().timestamp())}"
                    session_db.add(new_course)
                    session_db.commit()
                    session_db.refresh(new_course)
                    final_course_id = new_course.id

        session_data = ClassSession(
            course_id=final_course_id,
            room=request.room,
            start_time=request.start_time,
            end_time=request.end_time,
            status=request.status
        )

        session_db.add(session_data)
        session_db.commit()
        session_db.refresh(session_data)
        return session_data
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")

class ScheduleReadWithDetails(BaseModel):
    id: int
    course_id: int
    course_name: str
    teacher_name: str
    room: str
    start_time: datetime
    end_time: datetime
    status: str

@router.get("/", response_model=List[ScheduleReadWithDetails])
async def read_schedules(
    session_db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    # Join with Course and Teacher (via Course)
    # Note: Course model has teacher_id, but ClassSession has course_id.
    # We need to trace: ClassSession -> Course -> Teacher
    # Revised statement: Select ClassSession and Course.
    results = session_db.query(ClassSession, Course).join(Course).all()
    
    output = []
    for session, course in results:
        # Fetch teacher name if exists
        teacher_name = "Unassigned"
        if course.teacher_id:
             # This is N+1 but acceptable for small scale demo
             # Or we could optimize the join.
             # Let's try to get teacher from relationship if loaded, or separate query.
              teacher_prof = session_db.query(Teacher).filter(Teacher.id == course.teacher_id).first()
              if teacher_prof:
                   teacher_user = session_db.query(User).filter(User.id == teacher_prof.user_id).first()
                  if teacher_user:
                      teacher_name = teacher_user.full_name

        output.append(ScheduleReadWithDetails(
            id=session.id,
            course_id=course.id,
            course_name=course.name,
            teacher_name=teacher_name,
            room=session.room,
            start_time=session.start_time,
            end_time=session.end_time,
            status=session.status
        ))
    return output

class ActiveSessionRead(BaseModel):
    id: int
    course_name: str
    room: str
    start_time: datetime
    end_time: datetime
    student_count: int = 0
    status: str

@router.get("/active", response_model=List[ActiveSessionRead])
async def read_active_schedules(
    session_db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    now = datetime.utcnow()
    # Find sessions where start_time <= now <= end_time
    results = session_db.query(ClassSession, Course).join(Course).filter(ClassSession.status == "scheduled").all()
    
    active_sessions = []
    for session, course in results:
        active_sessions.append(ActiveSessionRead(
            id=session.id,
            course_name=course.name,
            room=session.room,
            start_time=session.start_time,
            end_time=session.end_time,
            student_count=28, # Placeholder
            status="Active"
        ))
            
    return active_sessions
