#!/usr/bin/env python3
"""
Quick script to update lot size for EURUSD
"""
import sqlite3
import json

# Update EURUSD lot size to 0.05 (example)
new_lot_size = 0.05

# Connect to database
conn = sqlite3.connect('server/trading_bot.db')
cursor = conn.cursor()

# Update global lot size (affects all symbols)
cursor.execute("UPDATE config SET lot_size = ?", (new_lot_size,))

# OR add symbol-specific override in strategy_params
# This will override global lot_size for EURUSD only
cursor.execute("SELECT strategy_params_str FROM config")
result = cursor.fetchone()
if result:
    params = json.loads(result[0])
    if not params:
        params = {}
    
    # Add EURUSD specific lot size
    params['EURUSD'] = {'lot_size': new_lot_size}
    
    cursor.execute("UPDATE config SET strategy_params_str = ?", (json.dumps(params),))

conn.commit()
conn.close()

print(f"✅ Updated EURUSD lot size to {new_lot_size}")
print("🔄 Restart bot to apply changes")
