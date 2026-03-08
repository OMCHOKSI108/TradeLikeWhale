
import os
import sys
from sqlalchemy import create_engine, text

# Add project root
current_file = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(os.path.dirname(current_file))
sys.path.insert(0, project_root)

from server.db_models import DATABASE_URL

def migrate():
    engine = create_engine(DATABASE_URL)
    with engine.connect() as conn:
        # Check if columns exist
        try:
            conn.execute(text("SELECT daily_sl_enabled FROM config LIMIT 1"))
            print("Column 'daily_sl_enabled' already exists.")
        except Exception:
            print("Adding 'daily_sl_enabled' column...")
            conn.execute(text("ALTER TABLE config ADD COLUMN daily_sl_enabled BOOLEAN DEFAULT 1"))
            
        try:
            conn.execute(text("SELECT lot_size FROM config LIMIT 1"))
            print("Column 'lot_size' already exists.")
        except Exception:
            print("Adding 'lot_size' column...")
            conn.execute(text("ALTER TABLE config ADD COLUMN lot_size FLOAT DEFAULT 0.01"))
            
        conn.commit()
        print("Migration V3 Safety Complete.")

if __name__ == "__main__":
    migrate()
