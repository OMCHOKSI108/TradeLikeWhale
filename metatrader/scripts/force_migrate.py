import sqlite3
import os

# Target root DB explicitly
DB_FILE = "D:/TRADE/XM_bot/Autonomous-Forex-Trading-Bot/local_trades.db"

def force_migrate():
    if not os.path.exists(DB_FILE):
        print(f"DB not found at {DB_FILE}")
        return

    print(f"Force migrating: {DB_FILE}")
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # Create users table
    try:
        cursor.execute("DROP TABLE IF EXISTS users")
        print("Dropped existing users table.")
        
        cursor.execute('''
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email VARCHAR,
                hashed_password VARCHAR,
                is_active BOOLEAN
            )
        ''')
        cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_email ON users (email)")
        cursor.execute("CREATE INDEX IF NOT EXISTS ix_users_id ON users (id)")
        print("Created/Verified users table.")
    except Exception as e:
         print(f"Error creating users table: {e}")

    # Create config table active_strategy_name
    try:
        cursor.execute("PRAGMA table_info(config)")
        columns = [info[1] for info in cursor.fetchall()]
        if 'active_strategy_name' not in columns:
             cursor.execute("ALTER TABLE config ADD COLUMN active_strategy_name TEXT")
             print("Added active_strategy_name to config.")
    except Exception as e:
        print(f"Config error: {e}")

    conn.commit()
    conn.close()
    print("Done.")

if __name__ == "__main__":
    force_migrate()
