import pytest
import sqlite3
from main import classify_response_mode, try_direct_table_query
from services.nlu_service import NLUPipeline, find_best_matching_column, extract_sorting_from_prompt
from services.intent_engine import parse_intent, compile_nlu_plan_to_intent

SCHEMA_CATALOG = [
    {
        "name": "users",
        "columns": [
            {"name": "id", "type": "INTEGER"},
            {"name": "full_name", "type": "TEXT"},
            {"name": "country", "type": "TEXT"},
            {"name": "last_login", "type": "TEXT"},
        ],
    },
    {
        "name": "orders",
        "columns": [
            {"name": "id", "type": "INTEGER"},
            {"name": "user_id", "type": "INTEGER"},
            {"name": "product_id", "type": "INTEGER"},
            {"name": "order_date", "type": "TEXT"},
            {"name": "quantity", "type": "INTEGER"},
        ],
    },
    {
        "name": "products",
        "columns": [
            {"name": "id", "type": "INTEGER"},
            {"name": "product_name", "type": "TEXT"},
            {"name": "price", "type": "REAL"},
        ],
    },
]


def test_typo_schema_exploration_classification():
    """Verify 'fetch all the tasbles' is classified as schema exploration and parsed correctly."""
    mode = classify_response_mode("fetch all the tasbles")
    assert mode == "schema_exploration"

    intent = parse_intent("fetch all the tasbles", SCHEMA_CATALOG)
    assert intent.table == "sqlite_master"
    assert "sqlite_master" in intent.to_sql()


def test_row_data_retrieval_classification():
    """Verify 'show 1 st entry of orders tables' is classified as data_retrieval and parses limit=1."""
    mode = classify_response_mode("show 1 st entry of orders tables")
    assert mode == "data_retrieval"

    pipeline = NLUPipeline(SCHEMA_CATALOG)
    res = pipeline.process("show 1 st entry of orders tables")
    plan = res["query_plan"]
    assert plan["limit"] == 1

    intent = compile_nlu_plan_to_intent(plan, SCHEMA_CATALOG)
    sql = intent.to_sql()
    assert "FROM orders" in sql
    assert "LIMIT 1" in sql


def test_fuzzy_column_name_matching():
    """Verify fuzzy matching maps 'iuser d' to 'user_id'."""
    columns = ["id", "user_id", "product_id", "order_date", "quantity"]
    matched = find_best_matching_column("iuser d", columns)
    assert matched == "user_id"

    matched_clean = find_best_matching_column("iuser_d", columns)
    assert matched_clean == "user_id"


def test_sort_by_misspelled_column():
    """Verify 'sort the orders tables by iuser d' produces ORDER BY user_id."""
    mode = classify_response_mode("sort the orders tables by iuser d")
    assert mode == "data_retrieval"

    direct_sql = try_direct_table_query("sort the orders tables by iuser d", SCHEMA_CATALOG)
    assert direct_sql is None  # Must NOT be intercepted by direct table lookup

    pipeline = NLUPipeline(SCHEMA_CATALOG)
    res = pipeline.process("sort the orders tables by iuser d")
    plan = res["query_plan"]
    assert len(plan["sorting"]) > 0
    assert "user_id" in plan["sorting"][0]["column"]

    intent = compile_nlu_plan_to_intent(plan, SCHEMA_CATALOG)
    sql = intent.to_sql()
    assert "ORDER BY" in sql
    assert "user_id" in sql


def test_sorted_orders_tables_default():
    """Verify 'sorted orders tables' produces ORDER BY id."""
    pipeline = NLUPipeline(SCHEMA_CATALOG)
    res = pipeline.process("sorted orders tables")
    plan = res["query_plan"]
    assert len(plan["sorting"]) > 0

    intent = compile_nlu_plan_to_intent(plan, SCHEMA_CATALOG)
    sql = intent.to_sql()
    assert "ORDER BY" in sql


def test_sort_the_orders_by_user_id_schema_pass():
    """Verify parse_intent('sort the orders by user_id', SCHEMA_CATALOG) targets 'orders' table."""
    intent = parse_intent("sort the orders by user_id", SCHEMA_CATALOG)
    assert intent.table == "orders"
    sql = intent.to_sql()
    assert "FROM orders" in sql
    assert "ORDER BY" in sql
    assert "user_id" in sql


def test_conversational_history_sort_by_names():
    """Verify 'sort by names' with history_context targets 'users' table and orders by full_name ASC."""
    pipeline = NLUPipeline(SCHEMA_CATALOG)
    history = {"last_table_name": "users", "prior_turns": [{"role": "assistant_sql", "content": 'SELECT * FROM "users"'}]}
    res = pipeline.process("sort by names", history_context=history)
    plan = res["query_plan"]
    assert "users" in plan["required_tables"]
    assert len(plan["sorting"]) > 0
    assert "full_name" in plan["sorting"][0]["column"]

    intent = compile_nlu_plan_to_intent(plan, SCHEMA_CATALOG)
    sql = intent.to_sql()
    assert "FROM users" in sql
    assert "ORDER BY" in sql
    assert "full_name" in sql


def test_show_order_table_direct_query():
    """Verify 'show order table' and 'show order tavble' match 'orders' table directly."""
    sql1 = try_direct_table_query("show order table", SCHEMA_CATALOG)
    assert sql1 == 'SELECT * FROM "orders"'

    sql2 = try_direct_table_query("show order tavble", SCHEMA_CATALOG)
    assert sql2 == 'SELECT * FROM "orders"'


def test_direct_table_query_bypass_logic():
    """Verify simple prompts use direct query, while prompts with modifiers bypass it."""
    # Simple direct query -> matches
    assert try_direct_table_query("show nkya", [{"name": "nkya", "columns": []}]) == 'SELECT * FROM "nkya"'
    assert try_direct_table_query("users", SCHEMA_CATALOG) == 'SELECT * FROM "users"'
    assert try_direct_table_query("show order table", SCHEMA_CATALOG) == 'SELECT * FROM "orders"'
    assert try_direct_table_query("show order tavble", SCHEMA_CATALOG) == 'SELECT * FROM "orders"'

    # Queries with modifiers -> bypass direct lookup
    assert try_direct_table_query("sort the orders tables by iuser d", SCHEMA_CATALOG) is None
    assert try_direct_table_query("show 1 st entry of orders tables", SCHEMA_CATALOG) is None
    assert try_direct_table_query("sorted orders tables", SCHEMA_CATALOG) is None
    assert try_direct_table_query("sort the orders by user_id", SCHEMA_CATALOG) is None
    assert try_direct_table_query("sort by names", SCHEMA_CATALOG) is None
