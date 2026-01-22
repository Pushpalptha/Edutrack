from fastapi import Depends, HTTPException, Header
from sqlalchemy.orm import Session
from database import get_db
from models import User, UserRole
from passlib.context import CryptContext
from typing import Optional

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

def get_password_hash(password: str):
    return pwd_context.hash(password)

def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

async def get_current_active_user(
    x_user_id: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    """
    Temporary authentication dependency that relies on X-User-ID header.
    In a production app, this would verify a JWT token.
    """
    if not x_user_id:
        # For development, if no header is provided, return a mock admin
        mock_admin = db.query(User).filter(User.role == UserRole.ADMIN).first()
        if mock_admin:
            return mock_admin
        
        # If no admin in DB, create one or raise error
        raise HTTPException(status_code=401, detail="X-User-ID header missing")

    from sqlalchemy import or_
    
    # Define filters for all string-based identity columns
    filters = [
        User.email == x_user_id,
        User.student_id == x_user_id,
        User.teacher_id == x_user_id,
        User.login_id == x_user_id
    ]

    # Only include the integer ID column if the input is numeric
    if x_user_id.isdigit():
        filters.append(User.id == int(x_user_id))
    
    user = db.query(User).filter(or_(*filters)).first()
    
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return user
