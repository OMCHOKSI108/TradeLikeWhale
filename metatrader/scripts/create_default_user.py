import sys
import sqlite3
import os
from pathlib import Path

# Add project root to path
current_file = Path(__file__).resolve()
project_root = current_file.parents[1]
sys.path.insert(0, str(project_root))

from server.auth import pwd_context

DB_FILE = "D:/TRADE/XM_bot/Autonomous-Forex-Trading-Bot/local_trades.db"

def create_user(email, password):
    if not os.path.exists(DB_FILE):
        print(f"DB not found: {DB_FILE}")
        return

    print(f"Directly connecting to: {DB_FILE}")
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    hashed_password = pwd_context.hash(password)

    try:
        # Check if user exists
        cursor.execute("SELECT id FROM users WHERE email = ?", (email,))
        existing = cursor.fetchone()
        
        if existing:
            print(f"User {email} already exists. Updating password...")
            cursor.execute("UPDATE users SET hashed_password = ? WHERE email = ?", (hashed_password, email))
        else:
            print(f"Creating user {email}...")
            cursor.execute("INSERT INTO users (email, hashed_password, is_active) VALUES (?, ?, ?)", 
                           (email, hashed_password, True))
        
        conn.commit()
        print("Success.")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    create_user("admin@example.com", "admin123")
