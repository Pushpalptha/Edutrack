from database import engine
from sqlalchemy import text

def migrate():
    with engine.connect() as conn:
        try:
            # Check if column exists
            # PostgreSQL specific check or just try adding it
            conn.execute(text("ALTER TABLE users ADD COLUMN clerk_id VARCHAR;"))
            conn.execute(text("CREATE UNIQUE INDEX ix_users_clerk_id ON users (clerk_id);"))
            print("Added clerk_id column.")
        except Exception as e:
            print(f"clerk_id might already exist or error: {e}")
        
        try:
            conn.execute(text("ALTER TABLE users ALTER COLUMN password DROP NOT NULL;"))
            print("Made password nullable.")
        except Exception as e:
            print(f"Error altering password column: {e}")
            
        conn.commit()

if __name__ == "__main__":
    migrate()
