"""
Migration script to add missing columns to users table.
Run this to update the database schema.
"""

from sqlalchemy import create_engine, text
from database import SQLALCHEMY_DATABASE_URL
import os
from dotenv import load_dotenv

load_dotenv()

def migrate():
    engine = create_engine(SQLALCHEMY_DATABASE_URL)
    
    with engine.connect() as conn:
        # Start transaction
        trans = conn.begin()
        
        try:
            # Add full_name column if it doesn't exist
            conn.execute(text("""
                ALTER TABLE users 
                ADD COLUMN IF NOT EXISTS full_name VARCHAR;
            """))
            
            # Add hashed_password column if it doesn't exist
            conn.execute(text("""
                ALTER TABLE users 
                ADD COLUMN IF NOT EXISTS hashed_password VARCHAR;
            """))
            
            # Add is_active column if it doesn't exist
            conn.execute(text("""
                ALTER TABLE users 
                ADD COLUMN IF NOT EXISTS is_active BOOLEAN DEFAULT TRUE;
            """))
            
            # Add parent_id column if it doesn't exist
            conn.execute(text("""
                ALTER TABLE users 
                ADD COLUMN IF NOT EXISTS parent_id VARCHAR;
            """))
            
            # Update full_name from name for existing records
            conn.execute(text("""
                UPDATE users 
                SET full_name = name 
                WHERE full_name IS NULL;
            """))
            
            # Update is_active to TRUE for existing records
            conn.execute(text("""
                UPDATE users 
                SET is_active = TRUE 
                WHERE is_active IS NULL;
            """))
            
            trans.commit()
            print("✅ Migration completed successfully!")
            print("   - Added full_name column")
            print("   - Added hashed_password column")
            print("   - Added is_active column")
            print("   - Added parent_id column")
            print("   - Populated full_name from name")
            print("   - Set is_active to TRUE for existing users")
            
        except Exception as e:
            trans.rollback()
            print(f"❌ Migration failed: {e}")
            raise

if __name__ == "__main__":
    migrate()
