import sys
from pathlib import Path
from sqlalchemy import text

# Add root to path
current_file = Path(__file__).resolve()
project_root = current_file.parents[1]
sys.path.insert(0, str(project_root))

from server.db_models import engine

def migrate():
    print(f"Connecting to DB: {engine.url}")
    with engine.connect() as conn:
        try:
            # Check for column in config table
            # SQLite specific pragma
            result = conn.execute(text("PRAGMA table_info(config)"))
            columns = [row[1] for row in result.fetchall()]
            
            if "strategy_params_str" not in columns:
                print("Adding strategy_params_str column...")
                conn.execute(text("ALTER TABLE config ADD COLUMN strategy_params_str TEXT DEFAULT '{}'"))
                conn.commit()
                print("Migration successful.")
            else:
                print("Column 'strategy_params_str' already exists.")
                
        except Exception as e:
            print(f"Migration error: {e}")

if __name__ == "__main__":
    migrate()
