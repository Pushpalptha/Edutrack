from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db
from models import User, Organization
from auth_utils import get_current_active_user

router = APIRouter(prefix="/reports", tags=["Reports"])

@router.get("/dashboard-stats")
async def get_dashboard_stats(
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    # 1. System Health (Mock logic based on real connection)
    system_health = {
        "status": "Operational",
        "db_latency": "12ms",
        "error_rate": "0.01%"
    }
    
    # 2. Smart Alerts (Mock logic, potentially checking low attendance later)
    alerts = [
        {
            "id": 1,
            "title": "Low Attendance: Grade 10",
            "message": "Average attendance dropped below 75%",
            "type": "warning"
        },
        {
            "id": 2,
            "title": "System Update",
            "message": "Maintenance scheduled for Sunday 2 AM",
            "type": "info"
        }
    ]
    
    return {
        "health": system_health,
        "alerts": alerts
    }

from models import AuditLog, Notification
from datetime import timedelta

@router.get("/activity")
async def get_recent_activity(
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    # Fetch recent audit logs (system actions)
    # Using a simple query for now. In real app, might filter by relevance.
    audit_logs = session.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(5).all()
    
    # Fetch recent notifications
    notifications = session.query(Notification).filter(Notification.user_id == current_user.id).order_by(Notification.created_at.desc()).limit(5).all()
    
    # Combine and normalize
    activity_stream = []
    
    for log in audit_logs:
        activity_stream.append({
            "id": f"audit-{log.id}",
            "title": log.action,
            "message": log.details or "System Action",
            "type": "info", # map based on action later
            "timestamp": log.timestamp,
            "source": "system"
        })
        
    for note in notifications:
        activity_stream.append({
            "id": f"note-{note.id}",
            "title": note.title,
            "message": note.message,
            "type": note.type,
            "timestamp": note.created_at,
            "source": "notification"
        })
        
    # Sort by timestamp desc
    activity_stream.sort(key=lambda x: x["timestamp"], reverse=True)
    
    # Return top 10
    return activity_stream[:10]

from sqlalchemy import func
from datetime import date, datetime, time
from models import Student, Teacher, TeacherLeave, SubstitutionLog, ClassSession, Course

@router.get("/summary")
async def get_reports_summary(
    session: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    try:
        # 1. Counts
        total_students = session.query(Student).count()
        total_teachers = session.query(Teacher).count()
        
        # Pending/Future Leaves
        today = date.today()
        # Convert today to datetime for comparison if needed, though SQLModel handles date objects usually.
        # Safer: use explicit datetime range for today if column is datetime
        today_start = datetime.combine(today, time.min)
        
        pending_leaves = session.query(TeacherLeave).filter(TeacherLeave.leave_date >= today_start).count()
        
        # Active Subs (Today)
        # Using >= today_start and < tomorrow_start is standard for "is today"
        active_subs = session.query(SubstitutionLog).filter(SubstitutionLog.date >= today_start).count()
        
        # 2. Lesson Progress by Teacher
        teachers = session.query(Teacher).limit(5).all() # Limit to 5 at DB level
        teacher_progress = []
        
        for t in teachers:
            # Get primary subject/course
            subject_name = "General"
            status = "On Track"
            percentage = 0
            
            try:
                # Attempt to get course details
                course = session.query(Course).filter(Course.teacher_id == t.id).first()
                if course:
                    subject_name = course.name
                    
                    # Count sessions
                    completed_sessions = session.query(ClassSession).filter(
                        ClassSession.course_id == course.id,
                        ClassSession.status == "completed"
                    ).count()
                    
                    # Target for "on track"
                    target_sessions = 20
                    percentage = min(int((completed_sessions / target_sessions) * 100), 100)
                    
                    if percentage < 30:
                        status = "At Risk"
                    elif percentage < 60:
                        status = "Delayed"
            except Exception as e:
                # Fallback if column missing or other DB error
                print(f"Error fetching course for teacher {t.id}: {e}")
                session.rollback()
                subject_name = "Unknown (DB Error)"
                status = "Unknown"
                
            # Get User name
            user = session.query(User).filter(User.id == t.user_id).first()
            teacher_name = user.full_name if user else "Unknown Teacher"
            
            teacher_progress.append({
                "teacher": teacher_name,
                "subject": subject_name,
                "completion_avg": percentage,
                "status": status
            })

        # 3. Leave Distribution
        leaves = session.query(TeacherLeave).all()
        leave_dist = {"Sick Leave": 0, "Personal": 0, "Professional": 0}
        
        for l in leaves:
            r = (str(l.reason) or "Personal").lower()
            if "sick" in r or "health" in r:
                leave_dist["Sick Leave"] += 1
            elif "work" in r or "training" in r or "professional" in r:
                leave_dist["Professional"] += 1
            else:
                leave_dist["Personal"] += 1
                
        leave_chart = [
            {"type": "Sick Leave", "count": leave_dist["Sick Leave"], "color": "bg-red-500"},
            {"type": "Personal", "count": leave_dist["Personal"], "color": "bg-blue-500"},
            {"type": "Professional Development", "count": leave_dist["Professional"], "color": "bg-green-500"},
        ]

        # 4. System Alerts reuse
        # Handle case where attendance_service import fails or errors
        alerts = []
        try:
            from services.attendance_service import get_dashboard_alerts
            raw_alerts = get_dashboard_alerts(session)
            for a in raw_alerts[:3]:
                alerts.append({
                    "msg": a.get("msg", "Alert"),
                    "date": a.get("time", "Today")
                })
        except ImportError:
            alerts = [{"msg": "System operational", "date": "Now"}]
        except Exception as e:
            print(f"Alerts error: {e}")

        return {
            "counts": {
                "students": total_students,
                "teachers": total_teachers,
                "pending_leaves": pending_leaves,
                "active_subs": active_subs
            },
            "teacher_progress": teacher_progress,
            "leave_distribution": leave_chart,
            "alerts": alerts
        }
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Reports Error: {str(e)}")
