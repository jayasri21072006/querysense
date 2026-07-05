import os
import sqlitecloud
from dotenv import load_dotenv

# Load explicitly
load_dotenv()
conn_str = os.getenv("DB_CONNECTION_STRING")

print(f"--- DEBUGGING CONNECTION ---")
print(f"Connection String: {conn_str}")

try:
    # Attempt connection
    conn = sqlitecloud.connect(conn_str)
    print("1. Successfully connected to SQLite Cloud node.")
    
    # Attempt DB selection
    conn.execute("USE DATABASE querysense.db")
    print("2. Successfully selected database 'querysense.db'.")
    
    # Attempt a simple query
    res = conn.execute("SELECT 1")
    print("3. Query executed! Connection is healthy.")
    conn.close()
except Exception as e:
    print(f"!!! CRITICAL ERROR !!!")
    print(e)