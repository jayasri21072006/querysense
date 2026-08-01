import sqlitecloud
import os

conn_str = "sqlitecloud://<YOUR-HOST>:<PORT>/<DATABASE>?apikey=<YOUR_API_KEY>"
conn = sqlitecloud.connect(conn_str)
conn.execute("USE DATABASE querysense")

print("Executing: SELECT id, full_name, country FROM users LIMIT 5;")
cursor = conn.execute("SELECT id, full_name, country FROM users LIMIT 5;")
columns = [desc[0] for desc in cursor.description] if cursor.description else []
rows = cursor.fetchall()
print("Columns:", columns)
print("Rows:", rows)
print("Dict format:", [dict(zip(columns, row)) for row in rows])

print("\nExecuting: SELECT COUNT(*) FROM users;")
cursor = conn.execute("SELECT COUNT(*) FROM users;")
columns = [desc[0] for desc in cursor.description] if cursor.description else []
rows = cursor.fetchall()
print("Columns:", columns)
print("Rows:", rows)
print("Dict format:", [dict(zip(columns, row)) for row in rows])

conn.close()
