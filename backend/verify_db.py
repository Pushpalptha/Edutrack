import sys
try:
    from database import engine
    from sqlalchemy import text
except ImportError as e:
    print(f"Import failed: {e}", flush=True)
    sys.exit(1)
except Exception as e:
    print(f"Unexpected error during import: {e}", flush=True)
    sys.exit(1)

def check_connection():
    print("Attempting to connect...", flush=True)
    try:
        with engine.connect() as connection:
            result = connection.execute(text("SELECT 1"))
            print("Database connection successful!", flush=True)
            return True
    except Exception as e:
        print(f"Database connection failed: {e}", flush=True)
        return False

if __name__ == "__main__":
    success = check_connection()
    if success:
        sys.exit(0)
    else:
        sys.exit(1)
