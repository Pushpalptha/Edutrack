import sys
print("Script Starting...", flush=True)

try:
    from sqlalchemy.orm import Session
    from database import SessionLocal, engine
    from models import User
except Exception as e:
    print(f"Import Error: {e}", flush=True)
    sys.exit(1)

def check_user(user_id):
    print("Creating session...", flush=True)
    db: Session = SessionLocal()
    try:
        print(f"Checking for user with ID: {user_id}", flush=True)
        user = db.query(User).filter(
            (User.student_id == user_id) | 
            (User.teacher_id == user_id) |
            (User.login_id == user_id)
        ).first()

        if user:
            print(f"User FOUND: ID={user.id}, Name={user.name}, Email={user.email}, Role={user.role}, StudentID={user.student_id}", flush=True)
        else:
            print("User NOT FOUND.", flush=True)
            
        # List all users to see what's there
        print("\nListing all users:", flush=True)
        users = db.query(User).all()
        for u in users:
            print(f"- {u.name} (Role: {u.role}) [Student ID: {u.student_id}] [Teacher ID: {u.teacher_id}]", flush=True)

    except Exception as e:
        print(f"Error: {e}", flush=True)
    finally:
        db.close()

if __name__ == "__main__":
    check_user("S004")
