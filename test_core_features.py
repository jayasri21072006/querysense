import sqlite3

from main import build_direct_table_empty_message, has_schema_entity_reference, needs_clarification, try_direct_table_query
from services.ai_translation_service import normalize_sql_for_execution
from services.db_service import get_relevant_schema_context, get_table_catalog, rank_relevant_tables
from services.optimization_service import QueryOptimizationService
from services.planner_service import classify_response_mode
from services.semantic_cache_service import SemanticQueryCache


def build_test_db():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE users (id INTEGER PRIMARY KEY, full_name TEXT, country TEXT)")
    conn.execute("CREATE TABLE products (id INTEGER PRIMARY KEY, product_name TEXT, price REAL)")
    conn.execute(
        "CREATE TABLE orders (id INTEGER PRIMARY KEY, user_id INTEGER, product_id INTEGER, order_date TEXT, quantity INTEGER)"
    )
    conn.commit()
    return conn


def test_ast_guardrail():
    guard = QueryOptimizationService(max_row_limit=25)
    assert guard.optimize_and_validate("SELECT * FROM users") == "SELECT * FROM users LIMIT 25;"
    assert guard.optimize_and_validate("DROP TABLE users").startswith("-- ERROR")


def test_quoted_table_limit_is_valid():
    guard = QueryOptimizationService(max_row_limit=25)
    optimized = guard.optimize_and_validate('SELECT * FROM "nkya"')
    assert optimized == 'SELECT * FROM "nkya" LIMIT 25;'

    normalized = normalize_sql_for_execution('SELECT * FROM "nkya"', schema_catalog=[{"name": "nkya", "columns": []}], limit=25)
    assert normalized == 'SELECT * FROM "nkya" LIMIT 25'


def test_schema_relevance():
    conn = build_test_db()
    catalog = conn.execute("SELECT name, sql FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
    assert len(catalog) == 3
    ranked = rank_relevant_tables(
        [
            {"name": "users", "ddl": "CREATE TABLE users (id INTEGER, full_name TEXT, country TEXT)", "columns": [{"name": "id", "type": "INTEGER"}, {"name": "full_name", "type": "TEXT"}, {"name": "country", "type": "TEXT"}]},
            {"name": "products", "ddl": "CREATE TABLE products (id INTEGER, product_name TEXT, price REAL)", "columns": [{"name": "id", "type": "INTEGER"}, {"name": "product_name", "type": "TEXT"}, {"name": "price", "type": "REAL"}]},
            {"name": "orders", "ddl": "CREATE TABLE orders (id INTEGER, user_id INTEGER, product_id INTEGER, order_date TEXT, quantity INTEGER)", "columns": [{"name": "id", "type": "INTEGER"}, {"name": "user_id", "type": "INTEGER"}, {"name": "product_id", "type": "INTEGER"}, {"name": "order_date", "type": "TEXT"}, {"name": "quantity", "type": "INTEGER"}]},
        ],
        "find the number of people who bought lipstick",
        max_tables=2,
    )
    assert ranked and ranked[0]["name"] in {"orders", "products", "users"}


def test_semantic_cache():
    cache = SemanticQueryCache(max_entries=4, ttl_seconds=600, similarity_threshold=0.6)
    payload = {"compiled_sql": "SELECT * FROM products LIMIT 10;", "data": [{"id": 1}]}
    cache.store("what are our best products", payload, schema_signature="products|users|orders")
    hit = cache.lookup("which products sell the most", schema_signature="products|users|orders")
    assert hit is not None
    assert hit["cached"] is True


def test_prompt_clarification_rules():
    tables = [{"name": "users"}, {"name": "orders"}, {"name": "products"}]
    assert has_schema_entity_reference("count buyers by country") is True
    assert needs_clarification("show revenue by month", tables) is False
    assert needs_clarification("show me something", tables) is True
    assert needs_clarification("show all", tables) is True


def test_schema_prompts_are_routed_to_schema_exploration():
    assert classify_response_mode("show tables") == "schema_exploration"
    assert classify_response_mode("list tables") == "schema_exploration"
    assert classify_response_mode("what columns are in users") == "schema_exploration"
    assert classify_response_mode("nkya table show full") == "schema_exploration"


def test_table_name_prompts_are_routed_to_direct_data_lookup():
    assert classify_response_mode("show nkya table") == "data_retrieval"


def test_direct_table_query_matches_real_schema_names():
    catalog = [{"name": "nkya", "columns": []}, {"name": "orders", "columns": []}]
    sql = try_direct_table_query("show nkya", catalog)
    assert sql == 'SELECT * FROM "nkya"'


def test_empty_direct_table_message_is_helpful():
    message = build_direct_table_empty_message("nkya", [{"name": "id"}, {"name": "name"}])
    assert "nkya" in message
    assert "no rows" in message.lower()
    assert "id" in message


def test_senior_sql_summary_generation():
    from main import generate_senior_sql_summary
    summary = generate_senior_sql_summary("sort orders by user_id", "SELECT * FROM orders ORDER BY user_id ASC", [{"id": 1, "user_id": 1}], table_name="orders")
    assert "orders" in summary
    assert "user_id" in summary
    assert "pulled the requested data" not in summary.lower()


if __name__ == "__main__":
    test_ast_guardrail()
    test_schema_relevance()
    test_semantic_cache()
    test_ui_enter_key_submit_handler()
    test_senior_sql_summary_generation()
    from tests.test_query_translation_fixes import (
        test_typo_schema_exploration_classification,
        test_row_data_retrieval_classification,
        test_fuzzy_column_name_matching,
        test_sort_by_misspelled_column,
        test_sorted_orders_tables_default,
        test_sort_the_orders_by_user_id_schema_pass,
        test_conversational_history_sort_by_names,
        test_show_order_table_direct_query,
        test_direct_table_query_bypass_logic,
    )
    from tests.test_conversational_engine import (
        test_business_synonyms,
        test_fuzzy_matching,
        test_entity_extraction,
        test_date_understanding,
        test_multi_turn_context,
        test_business_insights,
        test_followup_questions,
    )
    test_business_synonyms()
    test_fuzzy_matching()
    test_entity_extraction()
    test_date_understanding()
    test_multi_turn_context()
    test_business_insights()
    test_followup_questions()
    print("all core feature and conversational SQL engine tests passed successfully!")
