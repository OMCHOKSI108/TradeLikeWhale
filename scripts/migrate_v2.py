import sys
from pathlib import Path
from sqlalchemy import text

# Add root to path
current_file = Path(__file__).resolve()
project_root = current_file.parents[1]
sys.path.insert(0, str(project_root))

from server.db_models import engine, Base, TradeHistory, Notification, PerformanceMetric

def migrate():
    print(f"Connecting to DB: {engine.url}")
    
    # Create new tables
    print("Creating new tables (TradeHistory, Notification, PerformanceMetric)...")
    Base.metadata.create_all(bind=engine)
    
    # Check if 'trade_history' exists to confirm
    with engine.connect() as conn:
        try:
            result = conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='trade_history'"))
            if result.fetchone():
                print("Table 'trade_history' verification successful.")
            else:
                print("Error: Table 'trade_history' not found after creation.")
                
            # Check for 'volume' column in 'trades' table (upgrade existing table)
            # This is harder in SQLite. For now, we assume 'trades' is flexible or we just use new tables.
            # The user code added 'volume' etc to 'Trade'.
            # We should try to alter 'trades' table if possible.
            
            print("Checking 'trades' table schema...")
            result = conn.execute(text("PRAGMA table_info(trades)"))
            columns = [row[1] for row in result.fetchall()]
            
            new_cols = {
                'volume': 'FLOAT',
                'open_price': 'FLOAT',
                'close_price': 'FLOAT',
                'sl': 'FLOAT',
                'tp': 'FLOAT',
                'open_time': 'DATETIME',
                'close_time': 'DATETIME',
                'commission': 'FLOAT',
                'swap': 'FLOAT',
                'strategy': 'VARCHAR',
                'comment': 'TEXT',
                'status': 'VARCHAR'
            }
            
            for col, dtype in new_cols.items():
                if col not in columns:
                    print(f"Adding column '{col}' to 'trades' table...")
                    try:
                        conn.execute(text(f"ALTER TABLE trades ADD COLUMN {col} {dtype}"))
                    except Exception as e:
                        print(f"Failed to add {col}: {e}")
            
            conn.commit()
            print("Migration V2 successful.")
            
        except Exception as e:
            print(f"Migration error: {e}")

if __name__ == "__main__":
    migrate()
