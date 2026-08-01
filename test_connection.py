"""Quick connection test for the SQLite Cloud connection string."""
import sqlitecloud

CONN_STR = "sqlitecloud://<YOUR-HOST>:<PORT>/<DATABASE>?apikey=<YOUR_API_KEY>"

print("=" * 60)
print("QuerySense - SQLite Cloud Connection Test")
print("=" * 60)
print(f"Connecting to: {CONN_STR[:60]}...")

try:
    conn = sqlitecloud.connect(CONN_STR)
    print("[OK] Connected to SQLite Cloud node.")

    # List available databases
    try:
        result = conn.execute("LIST DATABASES")
        dbs = result.fetchall()
        print(f"[OK] Available databases: {[row[0] for row in dbs]}")
    except Exception as e:
        print(f"[WARN] Could not list databases: {e}")

    # Try a simple query
    try:
        res = conn.execute("SELECT 1")
        row = res.fetchone()
        print(f"[OK] Test query result: {row}")
    except Exception as e:
        print(f"[WARN] Test query failed: {e}")

    # Try to list tables in the default database
    try:
        tables_result = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
        )
        tables = [row[0] for row in tables_result.fetchall()]
        print(f"[OK] Tables in current database: {tables}")
    except Exception as e:
        print(f"[WARN] Could not list tables: {e}")

    conn.close()
    print("\n[SUCCESS] Connection string is valid and working!")
    print("The app works as a conversational SQL engine over this database.")

except Exception as e:
    print(f"\n[FAILED] Connection error: {e}")
    print("Check the connection string and API key.")
