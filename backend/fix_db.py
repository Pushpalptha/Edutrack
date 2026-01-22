from sqlalchemy import text, inspect
from database import engine
import os

def fix_database():
    print(f"Using DATABASE_URL from environment: {os.getenv('DATABASE_URL')}")
    
    try:
        inspector = inspect(engine)
        columns = [c['name'] for c in inspector.get_columns('users')]
        print(f"Current columns in 'users' table: {columns}")
        
        if 'parent_id' not in columns:
            print("Column 'parent_id' is missing. Attempting to add it...")
            with engine.connect() as conn:
                conn.execute(text("ALTER TABLE users ADD COLUMN parent_id VARCHAR;"))
                conn.commit()
                print("Successfully added 'parent_id' column.")
        else:
            print("Column 'parent_id' already exists.")
            
        # Verify again
        inspector = inspect(engine)
        columns = [c['name'] for c in inspector.get_columns('users')]
        print(f"Verified columns in 'users' table: {columns}")
        
        with open("db_fix.log", "w") as f:
            f.write(f"Columns: {columns}\n")
            f.write("Status: SUCCESS\n")
            
    except Exception as e:
        print(f"ERROR fixing database: {e}")
        with open("db_fix.log", "w") as f:
            f.write(f"Error: {e}\n")
            f.write("Status: FAILED\n")

if __name__ == "__main__":
    fix_database()
