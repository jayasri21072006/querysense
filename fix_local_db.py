import sqlite3
import os

db_path = os.path.abspath("querysense.db")
print(f"Fixing database at: {db_path}")

try:
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    # Create the missing system_metrics_log table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS system_metrics_log (
        log_id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        server_node TEXT,
        cpu_utilization REAL,
        memory_used_gb REAL,
        disk_io_ops INTEGER,
        network_traffic_mb REAL,
        status_code TEXT
    );
    """)
    
    # Insert some dummy rows so it has data
    cursor.execute("SELECT COUNT(*) FROM system_metrics_log;")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO system_metrics_log (timestamp, server_node, cpu_utilization) VALUES ('2023-10-01T10:00:00Z', 'node-1', 45.2);")
        cursor.execute("INSERT INTO system_metrics_log (timestamp, server_node, cpu_utilization) VALUES ('2023-10-01T10:05:00Z', 'node-1', 48.1);")
        cursor.execute("INSERT INTO system_metrics_log (timestamp, server_node, cpu_utilization) VALUES ('2023-10-01T10:10:00Z', 'node-2', 88.9);")
        
    conn.commit()
    print("✅ Successfully created system_metrics_log and inserted dummy data in local querysense.db!")
    conn.close()
except Exception as e:
    print(f"❌ ERROR: {e}")
