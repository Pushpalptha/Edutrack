from sqlalchemy import text
from database import engine

def add_parent_id_column():
    query = text("ALTER TABLE users ADD COLUMN IF NOT EXISTS parent_id VARCHAR;")
    try:
        with engine.connect() as conn:
            conn.execute(query)
            conn.commit()
            msg = "Successfully added parent_id column to users table."
            print(msg)
            with open("add_column.log", "w") as f:
                f.write(msg)
    except Exception as e:
        msg = f"Error adding column: {e}"
        print(msg)
        with open("add_column.log", "w") as f:
            f.write(msg)

if __name__ == "__main__":
    add_parent_id_column()
