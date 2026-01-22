import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
try:
    from database import SessionLocal
    db = SessionLocal()
    print("DB Connection Successful")
    db.close()
except Exception as e:
    print(f"DB Connection Failed: {e}")
