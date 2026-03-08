import sqlite3
import os

# Target possible DB locations
DB_FILES = ["local_trades.db", "../local_trades.db", "d:\\TRADE\\XM_bot\\Autonomous-Forex-Trading-Bot\\local_trades.db"]

def migrate_db(db_path):
    if not os.path.exists(db_path):
        print(f"Skipping {db_path}: File not found.")
        return

    print(f"Migrating database: {db_path}")
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # 1. Add active_strategy_name to config
    try:
        cursor.execute("PRAGMA table_info(config)")
        columns = [info[1] for info in cursor.fetchall()]
        if 'active_strategy_name' not in columns:
            cursor.execute("ALTER TABLE config ADD COLUMN active_strategy_name TEXT")
            print("  Added active_strategy_name to config table.")
        else:
            print("  Column active_strategy_name already exists in config.")
    except Exception as e:
        print(f"  Error adding active_strategy_name: {e}")

    # 2. Add strategy to trades
    try:
        cursor.execute("PRAGMA table_info(trades)")
        columns = [info[1] for info in cursor.fetchall()]
        if 'strategy' not in columns:
            cursor.execute("ALTER TABLE trades ADD COLUMN strategy TEXT")
            print("  Added strategy to trades table.")
        else:
            print("  Column strategy already exists in trades.")
    except Exception as e:
        print(f"  Error adding strategy: {e}")

    # 3. Create users table
    try:
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
        if not cursor.fetchone():
            print("  Creating users table...")
            cursor.execute('''
                CREATE TABLE users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    email VARCHAR,
                    hashed_password VARCHAR,
                    is_active BOOLEAN
                )
            ''')
            cursor.execute("CREATE UNIQUE INDEX ix_users_email ON users (email)")
            cursor.execute("CREATE INDEX ix_users_id ON users (id)")
            print("  Created users table.")
        else:
            print("  Users table already exists.")
    except Exception as e:
         print(f"  Error creating users table: {e}")

    conn.commit()
    conn.close()
    print(f"Migration complete for {db_path}.\n")

if __name__ == "__main__":
    # Deduplicate paths
    unique_paths = list(set([os.path.abspath(p) for p in DB_FILES]))
    for db in unique_paths:
        migrate_db(db)
