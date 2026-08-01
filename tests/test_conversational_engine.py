import pytest
from services.nlu_service import (
    NLUPipeline,
    resolve_synonyms,
    parse_date_expression,
    parse_entities_locally,
    find_best_matching_column,
)
from services.intent_engine import parse_intent
from main import generate_business_observations, generate_intelligent_followup_questions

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


def test_business_synonyms():
    """Requirement 3: Understand business synonyms."""
    assert resolve_synonyms("show buyers") == "show customers"
    assert resolve_synonyms("total turnover") == "total revenue"
    assert resolve_synonyms("list vendors") == "list suppliers"


def test_fuzzy_matching():
    """Requirement 4: Spelling mistakes correction."""
    cols = ["id", "full_name", "country", "last_login"]
    assert find_best_matching_column("custmer", cols) in [None, "id"]
    assert find_best_matching_column("names", cols) == "full_name"


def test_entity_extraction():
    """Requirement 2: Extract entities (countries, dates, quantities)."""
    entities = parse_entities_locally("Show orders from Canada in FY2025 for quantity > 2", SCHEMA_CATALOG)
    assert "Canada" in entities["countries"]
    assert 2025 in entities["years"]


def test_date_understanding():
    """Requirement 7: Date understanding."""
    date_res = parse_date_expression("orders from last month")
    assert date_res["start_date"] is not None
    assert date_res["end_date"] is not None


def test_multi_turn_context():
    """Requirement 1: Multi-turn conversation memory."""
    pipeline = NLUPipeline(SCHEMA_CATALOG)
    history = {"last_table_name": "users", "prior_turns": [{"role": "assistant_sql", "content": 'SELECT * FROM "users"'}]}
    res = pipeline.process("sort by names", history_context=history)
    assert "users" in res["query_plan"]["required_tables"]


def test_business_insights():
    """Requirement 12: Business Insights & Observations."""
    results = [{"id": 1, "price": 100}, {"id": 2, "price": 50}]
    observations = generate_business_observations("SELECT * FROM products ORDER BY price DESC", results)
    assert len(observations) >= 2
    assert "Top entry contributes" in observations[1]


def test_followup_questions():
    """Requirement 13: 3-5 Follow-Up Questions."""
    questions = generate_intelligent_followup_questions("show orders", SCHEMA_CATALOG, "SELECT * FROM orders", [{"id": 1}])
    assert len(questions) >= 3
    assert any("month" in q.lower() or "trend" in q.lower() or "year" in q.lower() for q in questions)
