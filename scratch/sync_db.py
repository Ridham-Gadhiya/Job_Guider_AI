import sys
import os

# Add the project root to path so we can import app modules
sys.path.append(os.getcwd())

from app.db.database import engine
from sqlalchemy import text

def force_sync():
    print("Force syncing database schema...")
    with engine.connect() as conn:
        try:
            # Directly try to add the column. If it exists, it will throw an error we can catch.
            conn.execute(text("ALTER TABLE jobs ADD COLUMN source VARCHAR"))
            conn.execute(text("COMMIT"))
            print("SUCCESS: Added 'source' column to 'jobs' table.")
        except Exception as e:
            if "already exists" in str(e).lower():
                print("OK: Column 'source' already exists.")
            else:
                print(f"ERROR: Could not add column: {e}")

if __name__ == "__main__":
    force_sync()
