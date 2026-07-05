import os
import sqlite3
from typing import List, Tuple

MIGRATIONS_DIR = os.path.join(os.path.dirname(__file__), '..', 'migrations')
SCHEMA_VERSION_TABLE = 'schema_version'

def ensure_schema_version_table(conn: sqlite3.Connection):
    conn.execute(f"""
        CREATE TABLE IF NOT EXISTS {SCHEMA_VERSION_TABLE} (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL
        )
    """)

def get_applied_versions(conn: sqlite3.Connection) -> List[int]:
    cursor = conn.execute(f"SELECT version FROM {SCHEMA_VERSION_TABLE} ORDER BY version")
    rows = cursor.fetchall()
    return [row[0] for row in rows]

def get_migration_files() -> List[Tuple[int, str]]:
    # Expect files named like 001_description.sql
    files = []
    if not os.path.exists(MIGRATIONS_DIR):
        os.makedirs(MIGRATIONS_DIR, exist_ok=True)
    for entry in os.listdir(MIGRATIONS_DIR):
        if entry.lower().endswith('.sql'):
            parts = entry.split('_', 1)
            try:
                version = int(parts[0])
                files.append((version, os.path.join(MIGRATIONS_DIR, entry)))
            except ValueError:
                continue
    files.sort(key=lambda x: x[0])
    return files

def apply_migration(conn, version: int, path: str):
    with open(path, 'r', encoding='utf-8') as f:
        sql = f.read()
    try:
        conn.execute("BEGIN TRANSACTION")
        # Split sql into individual statements to ensure compatibility across drivers
        # and execute them one by one.
        statements = [stmt.strip() for stmt in sql.split(';') if stmt.strip()]
        for stmt in statements:
            conn.execute(stmt)
        # Record successful migration
        conn.execute(f"INSERT INTO {SCHEMA_VERSION_TABLE} (version, applied_at) VALUES ({version}, datetime('now'))")
        conn.execute("COMMIT")
    except Exception as e:
        try:
            conn.execute("ROLLBACK")
        except Exception:
            pass
        print(f"[MIGRATION ERROR] Failed to apply version {version} from {os.path.basename(path)}: {str(e)}")
        raise e

def run_migrations(conn):
    ensure_schema_version_table(conn)
    applied = set(get_applied_versions(conn))
    for version, path in get_migration_files():
        if version not in applied:
            apply_migration(conn, version, path)
            print(f"[MIGRATION] Applied version {version} from {os.path.basename(path)}")
