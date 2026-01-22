from sqlalchemy.orm import Session
from sqlalchemy import func
from models import User, Teacher, Timetable, LeaveRequest
from datetime import datetime

def suggest_substitute(db: Session, leave_request: LeaveRequest) -> tuple[int, str]:
    """
    Find the best substitute teacher based on:
    1. Availability (checked against Timetable)
    2. Subject Specialization (matches absent teacher)
    """
    original_teacher_id = leave_request.teacher_id
    
    # Parse Date
    date_str = leave_request.leave_date
    try:
        if "T" in date_str:
             target_date = datetime.fromisoformat(date_str).date()
        else:
             target_date = datetime.strptime(date_str, "%Y-%m-%d").date()
    except:
        target_date = datetime.now().date()

    # Fixed Period (Assuming Period 1 for simplicity in this MVP, or could be passed)
    target_period = 1 

    # 1. Get Absent Teacher's Subject
    absent_profile = db.query(Teacher).filter(Teacher.user_id == original_teacher_id).first()
    subject_needed = absent_profile.subject_specialization if absent_profile else None

    # 2. Identify Busy Teachers (from Timetable)
    # Note: Timetable.date is DateTime, we compare date part
    busy_entries = db.query(Timetable).filter(
        func.date(Timetable.date) == target_date,
        Timetable.period == target_period
    ).all()
    
    # Set of busy teacher names (Assuming Timetable.teacher stores the Name)
    busy_names = {entry.teacher.lower() for entry in busy_entries if entry.teacher}

    # 3. Get All Candidate Teachers
    # Exclude the original teacher
    candidates = db.query(Teacher).join(User).filter(User.id != original_teacher_id).all()

    available_candidates = []
    for cand in candidates:
        cand_name = cand.user.name.lower() if cand.user.name else ""
        if cand_name not in busy_names:
            available_candidates.append(cand)

    if not available_candidates:
        # Fallback: Just return the first other teacher in DB if any exist, or None
        fallback = db.query(User).filter(User.role == 'teacher', User.id != original_teacher_id).first()
        if fallback:
            return fallback.id, "Forced Assignment (No free teachers found)"
        return None, "No teachers available"

    # 4. Rank Candidates
    # Priority: Subject Match
    if subject_needed:
        for cand in available_candidates:
            if cand.subject_specialization and subject_needed.lower() in cand.subject_specialization.lower():
                return cand.user_id, f"Matches Subject: {subject_needed}"

    # Fallback: First Available
    best_cand = available_candidates[0]
    return best_cand.user_id, "Available during this period"

from typing import List, Dict

def find_best_substitute(subject: str, candidates: List[Dict]) -> tuple[int, str]:
    """
    Legacy support for Admin Router.
    """
    if not candidates:
        return None, "No candidates available"
    
    # Simple match
    for c in candidates:
         # Check if 'subjects_taught' exists and matches
        if c.get("subjects_taught") and subject.lower() in c["subjects_taught"].lower():
            return c["id"], f"Expertise in {subject}"
            
    # Fallback to first available
    return candidates[0]["id"], "Available during this period"
