import sqlite3
import os

db_path = os.path.abspath("querysense.db")
print(f"Checking database at: {db_path}")

if not os.path.exists(db_path):
    print("❌ ERROR: querysense.db file does not exist at this path!")
else:
    try:
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        # 1. Check users table
        cursor.execute("SELECT * FROM users;")
        users = [dict(row) for row in cursor.fetchall()]
        print(f"\n✅ Users table row count: {len(users)}")
        print(f"User Data Sample: {users}")
        
        # 2. Check system_metrics_log table
        cursor.execute("SELECT * FROM system_metrics_log;")
        metrics = [dict(row) for row in cursor.fetchall()]
        print(f"\n✅ Metrics log row count: {len(metrics)}")
        
        conn.close()
    except Exception as e:
        print(f"❌ DATABASE ERROR: {e}")
