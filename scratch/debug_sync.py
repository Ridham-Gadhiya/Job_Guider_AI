import sys
import os
sys.path.append(os.getcwd())
from app.db.database import engine
from sqlalchemy import text

def debug_sync():
    print("Debugging database columns...")
    with engine.connect() as conn:
        # Check ALL columns for the 'jobs' table
        res = conn.execute(text("SELECT column_name FROM information_schema.columns WHERE table_name='jobs'"))
        columns = [row[0] for row in res.fetchall()]
        print(f"Columns in 'jobs' table: {columns}")
        
        if 'source' not in columns:
            print("Adding 'source' column...")
            conn.execute(text("ALTER TABLE jobs ADD COLUMN source VARCHAR"))
            conn.execute(text("COMMIT"))
            print("Added 'source' column.")
        else:
            print("'source' already present.")

if __name__ == "__main__":
    debug_sync()
