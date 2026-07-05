import os
import sys
import json
import time
import shutil
import sqlitecloud
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Insert current dir for imports
sys.path.insert(0, '.')

from services.throttling_service import ThrottlingService, hash_api_key, JAIL_FILE
from services.logger_service import AuditLogger
from services.migration_service import run_migrations, MIGRATIONS_DIR

def test_jail_persistence_and_hashing():
    print("--- Testing Jail Persistence & Hashing ---")
    # Clean up any old jail registry file
    if os.path.exists(JAIL_FILE):
        os.remove(JAIL_FILE)

    # Instantiate ThrottlingService (should load empty registry)
    service = ThrottlingService()
    # Configure low threshold for easy testing
    service.threshold = 2
    service.window_seconds = 10
    service.jail_seconds = 5

    api_key = "secret_hack_key_123"
    api_key_hash = hash_api_key(api_key)

    # 1. Verify key is not jailed
    assert not service.is_jailed(api_key_hash)

    # 2. Record 2 security violations (reaches threshold of 2)
    service.record_event(api_key_hash, "SECURITY_VIOLATION")
    service.record_event(api_key_hash, "SECURITY_VIOLATION")

    # 3. Check if key is now jailed
    assert service.is_jailed(api_key_hash)
    print(f"Key successfully jailed. Remaining time: {service.get_jail_remaining(api_key_hash)}s")

    # 4. Check that jail status was persisted to the JSON file
    assert os.path.exists(JAIL_FILE), "Jail status file should exist"
    with open(JAIL_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
        assert api_key_hash in data, "Hashed API key must be stored in the jail file"
        assert api_key not in data, "Raw API key MUST NOT be stored in the jail file"
        print("Verified: Hashed key exists in querysense_jail.json, raw key does not.")

    # 5. Simulate server restart by instantiating a new service
    new_service = ThrottlingService()
    assert new_service.is_jailed(api_key_hash), "New service instance should load jail status and keep key jailed"
    print("Verified: Jail status persists across service instantiation (server restart).")

    # Clean up
    if os.path.exists(JAIL_FILE):
        os.remove(JAIL_FILE)
    print("Jail Persistence & Hashing tests passed successfully!")

def test_migration_rollback_and_boot_halting():
    print("\n--- Testing Migration Rollback & Startup Halt ---")
    db_conn_str = os.getenv("DB_CONNECTION_STRING")
    if not db_conn_str:
        print("Skipping migration integration test: DB_CONNECTION_STRING not configured in env.")
        return

    # Temporarily override migration table name and migrations directory
    import services.migration_service as ms
    original_table = ms.SCHEMA_VERSION_TABLE
    ms.SCHEMA_VERSION_TABLE = 'test_schema_version'

    try:
        conn = sqlitecloud.connect(db_conn_str)
        conn.execute("USE DATABASE querysense.db")
    except Exception as e:
        print(f"Skipping migration integration test: Database is not reachable or is paused. ({e})")
        ms.SCHEMA_VERSION_TABLE = original_table
        return

    # Drop tables if exist to ensure clean state
    try:
        conn.execute("DROP TABLE IF EXISTS test_schema_version")
    except Exception:
        pass
    try:
        conn.execute("DROP TABLE IF EXISTS test_users")
    except Exception:
        pass

    # Create a broken migration file
    broken_migration_dir = os.path.join(os.path.dirname(__file__), 'migrations_temp')
    os.makedirs(broken_migration_dir, exist_ok=True)

    # Valid migration 001
    with open(os.path.join(broken_migration_dir, '001_create_table.sql'), 'w') as f:
        f.write("CREATE TABLE test_users (id INTEGER PRIMARY KEY, name TEXT);")

    # Broken migration 002 (syntax error)
    with open(os.path.join(broken_migration_dir, '002_broken.sql'), 'w') as f:
        f.write("ALTER TABLE test_users ADD COLUMN invalid_col TEXT;\nALTER TABLE non_existent_table ADD COLUMN crash TEXT;")

    original_dir = ms.MIGRATIONS_DIR
    ms.MIGRATIONS_DIR = broken_migration_dir

    try:
        # Run migrations - this should fail on version 002
        print("Running migrations with broken script...")
        run_migrations(conn)
        # If we reach here, it did not raise an exception, which is a bug!
        raise AssertionError("Migrations should have raised an exception and halted boot")
    except Exception as e:
        print(f"Exception successfully caught as expected: {e}")
        # Verify 001 was rolled back or version 2 was not applied
        applied_versions = ms.get_applied_versions(conn)
        assert 2 not in applied_versions, "Version 2 should NOT be in the schema_version table"
        print(f"Verified: Version 2 was not recorded in schema_version table. Applied versions: {applied_versions}")

    finally:
        # Restore original configuration and clean up temp migration files
        ms.MIGRATIONS_DIR = original_dir
        ms.SCHEMA_VERSION_TABLE = original_table
        shutil.rmtree(broken_migration_dir, ignore_errors=True)
        # Drop test tables
        try:
            conn.execute("DROP TABLE IF EXISTS test_schema_version")
        except Exception:
            pass
        try:
            conn.execute("DROP TABLE IF EXISTS test_users")
        except Exception:
            pass
        conn.close()

    print("Migration Rollback & Startup Halt tests passed successfully!")

def test_visualization_manifest_classification():
    print("\n--- Testing Visualization Manifest Classification ---")
    from services.intent_engine import classify_visualization, parse_intent
    
    # Test 1: Trend -> line_chart
    res1 = classify_visualization("Show me the trend of sales over the last year.")
    print(f"res1: {res1}")
    assert res1["preferred_view"] == "line_chart"
    assert res1["x_axis"] == "order_date"
    
    # Test 2: Compare -> bar_chart
    res2 = classify_visualization("Compare total revenue by product category.")
    print(f"res2: {res2}")
    assert res2["preferred_view"] == "bar_chart"
    assert res2["x_axis"] == "product_name"

    # Test 3: Single total/count/average -> kpi_card
    res3 = classify_visualization("What is the total number of users?")
    print(f"res3: {res3}")
    assert res3["preferred_view"] == "kpi_card"
    assert res3["x_axis"] is None
    assert res3["y_axis"] is None
    
    # Test 4: Default -> table
    res4 = classify_visualization("List all users from Canada.")
    print(f"res4: {res4}")
    assert res4["preferred_view"] == "table"
    assert res4["x_axis"] is None
    assert res4["y_axis"] is None
    
    # Test 5: False country detection prevention
    intent = parse_intent("give a time series grph from my db")
    print(f"intent filters for 'from my db': {intent.filters}")
    for f in intent.filters:
        assert "country" not in f, f"Should not have country filter, but got: {f}"

    # Test 6: Pie chart -> forced aggregation (no SELECT *)
    res_pie = classify_visualization("pie chart of customers and their orders")
    print(f"res_pie: {res_pie}")
    assert res_pie["preferred_view"] == "pie_chart"
    assert res_pie["x_axis"] == "full_name"

    # Test 7: Chart intent in parse_intent -> AGGREGATE with GROUP BY
    intent_pie = parse_intent("pie chart of customers and their orders")
    sql_pie = intent_pie.to_sql()
    print(f"pie chart SQL: {sql_pie}")
    assert intent_pie.operation == "AGGREGATE", f"Expected AGGREGATE, got {intent_pie.operation}"
    assert intent_pie.group_by is not None, "GROUP BY must be present for chart queries"
    assert "SELECT *" not in sql_pie, "Chart queries must never produce SELECT *"
    assert "GROUP BY" in sql_pie, "Chart queries must contain GROUP BY"

    # Test 8: Bar chart intent -> forced aggregation
    intent_bar = parse_intent("bar chart of products by revenue")
    sql_bar = intent_bar.to_sql()
    print(f"bar chart SQL: {sql_bar}")
    assert intent_bar.operation == "AGGREGATE"
    assert "GROUP BY" in sql_bar
    assert "SELECT *" not in sql_bar

    # Test 9: Generic "graph" -> forced aggregation
    intent_graph = parse_intent("give a time series grph from my db")
    sql_graph = intent_graph.to_sql()
    print(f"graph SQL: {sql_graph}")
    assert intent_graph.operation == "AGGREGATE", f"Expected AGGREGATE, got {intent_graph.operation}"
    assert "GROUP BY" in sql_graph
    assert "SELECT *" not in sql_graph

    print("Visualization classification tests passed successfully!")

if __name__ == '__main__':
    test_jail_persistence_and_hashing()
    test_visualization_manifest_classification()
    try:
        test_migration_rollback_and_boot_halting()
    except Exception as ex:
        print(f"Migration test failed: {ex}")
        sys.exit(1)
    print("\nALL SRE BEHAVIORS SUCCESSFULLY VERIFIED!")
