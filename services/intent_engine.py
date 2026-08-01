"""
Intent Engine - NLU-Based Heuristic Fallback Compiler
=====================================================
Parses user prompts into a structured QueryIntent before SQL generation.
Acts as a local fast-path compiler when the AI service is offline or bypassed.
"""
from __future__ import annotations

import re
from typing import Optional, Any
from services.nlu_service import NLUPipeline


class QueryIntent:
    """Structured representation of what the user is asking for, compiled from NLU plan."""

    def __init__(
        self,
        table: str,
        operation: str,
        columns: list[str],
        filters: list[str],
        order_by: Optional[str] = None,
        limit: Optional[int] = None,
        skip_limit: bool = False,
        joins: list[str] = None,
        group_by: Optional[str] = None,
        aggregation: Optional[str] = None,
        raw_override: Optional[str] = None,
    ):
        self.table = table
        self.operation = operation
        self.columns = columns
        self.filters = filters
        self.order_by = order_by
        self.limit = limit
        self.skip_limit = skip_limit
        self.joins = joins or []
        self.group_by = group_by
        self.aggregation = aggregation
        self.raw_override = raw_override

    def to_sql(self) -> str:
        """Render the compiled plan as a valid SQLite SELECT statement."""
        if self.raw_override:
            return self.raw_override.rstrip(";") + ";"

        # Determine select clause
        if self.operation == "COUNT":
            select_clause = "SELECT COUNT(*)"
        elif self.aggregation:
            select_cols = []
            if self.group_by:
                select_cols.append(self.group_by)
            select_cols.append(self.aggregation)
            select_clause = "SELECT " + ", ".join(select_cols)
        elif self.columns:
            select_clause = "SELECT " + ", ".join(self.columns)
        else:
            select_clause = "SELECT *"

        sql = f"{select_clause} FROM {self.table}"

        for join in self.joins:
            sql += f" {join}"

        if self.filters:
            sql += " WHERE " + " AND ".join(self.filters)

        if self.group_by:
            sql += f" GROUP BY {self.group_by}"

        if self.order_by:
            sql += f" ORDER BY {self.order_by}"

        if not self.skip_limit and self.limit is not None:
            sql += f" LIMIT {self.limit}"

        return sql.rstrip(";") + ";"


def compile_nlu_plan_to_intent(plan: dict[str, Any], schema_catalog: list[dict] | None = None) -> QueryIntent:
    """Translate an intermediate NLU query plan into a compiled QueryIntent."""
    required_tables = plan.get("required_tables") or ["customers"]
    main_table = required_tables[0] if required_tables else "customers"

    # Map primary select columns
    columns = []
    # If there is a schema catalog, map columns dynamically
    if schema_catalog:
        for t in schema_catalog:
            if t["name"] == main_table:
                # Select top 4 columns for readability
                columns = [f"{main_table}.{col['name']}" for col in t.get("columns", [])[:4]]
                break

    if not columns:
        columns = [f"{main_table}.*"]

    intent_type = plan.get("intent", "SHOW_DATA")
    operation = "SELECT"
    aggregation = None
    group_by = None
    order_by = None
    limit = 50

    # Handle aggregations & grouping based on intent
    if intent_type == "COUNT":
        operation = "COUNT"
    elif intent_type in ("SUM", "AVERAGE", "MAXIMUM", "MINIMUM"):
        metric_col = "price"
        if schema_catalog:
            # Find numerical columns
            for t in schema_catalog:
                if t["name"] in required_tables:
                    for col in t.get("columns", []):
                        col_name = col["name"].lower()
                        if col_name in ["total_amount", "amount", "price", "quantity", "stock_quantity", "rating"]:
                            metric_col = f"{t['name']}.{col['name']}"
                            break
        
        agg_functions = {
            "SUM": f"SUM({metric_col}) AS total_value",
            "AVERAGE": f"AVG({metric_col}) AS avg_value",
            "MAXIMUM": f"MAX({metric_col}) AS max_value",
            "MINIMUM": f"MIN({metric_col}) AS min_value",
        }
        aggregation = agg_functions[intent_type]
        operation = "AGGREGATE"

    # Add Group By if grouping columns are defined
    grouping_cols = plan.get("grouping")
    if grouping_cols:
        group_by = grouping_cols[0]
        operation = "AGGREGATE"

    # Extract limit from plan or entities (quantities or numbers)
    if plan.get("limit") is not None:
        limit = plan["limit"]
    else:
        entities = plan.get("entities") or {}
        numbers = entities.get("numbers") or entities.get("quantities") or []
        if numbers:
            limit = int(numbers[0])
        elif intent_type in ("TOP_K", "BOTTOM_K"):
            limit = 10

    # Add Sorting from NLU plan or for Max/Min/Top/Bottom queries
    sorting = plan.get("sorting")
    if sorting and isinstance(sorting, list) and len(sorting) > 0:
        sort_item = sorting[0]
        if isinstance(sort_item, dict):
            order_by = f"{sort_item['column']} {sort_item.get('direction', 'ASC')}"
        elif isinstance(sort_item, str):
            order_by = sort_item
    elif intent_type == "MAXIMUM" or intent_type == "TOP_K":
        metric = "price"
        if schema_catalog:
            for t in schema_catalog:
                if t["name"] in required_tables:
                    for col in t.get("columns", []):
                        if col["name"].lower() in ["price", "total_amount", "amount"]:
                            metric = f"{t['name']}.{col['name']}"
                            break
        order_by = f"{metric} DESC"
    elif intent_type == "MINIMUM" or intent_type == "BOTTOM_K":
        metric = "price"
        if schema_catalog:
            for t in schema_catalog:
                if t["name"] in required_tables:
                    for col in t.get("columns", []):
                        if col["name"].lower() in ["price", "total_amount", "amount"]:
                            metric = f"{t['name']}.{col['name']}"
                            break
        order_by = f"{metric} ASC"

    # Format filters
    filters = plan.get("filters") or []

    # Map payment method filter if present
    entities = plan.get("entities") or {}
    payment_methods = entities.get("payment_method")
    if payment_methods:
        filters.append(f"payment_method = '{payment_methods[0]}'")

    # Map country filter
    countries = entities.get("countries")
    if countries:
        country_col = "country"
        if schema_catalog:
            for t in schema_catalog:
                if t["name"] in required_tables:
                    for col in t.get("columns", []):
                        if col["name"].lower() in ["country", "shipping_country"]:
                            country_col = f"{t['name']}.{col['name']}"
                            break
        filters.append(f"{country_col} = '{countries[0]}'")

    # Map segment filter
    segments = entities.get("customer_segments") or entities.get("order_status")
    if segments:
        segment_col = "customer_segment"
        if schema_catalog:
            for t in schema_catalog:
                if t["name"] in required_tables:
                    for col in t.get("columns", []):
                        if col["name"].lower() in ["customer_segment", "status"]:
                            segment_col = f"{t['name']}.{col['name']}"
                            break
        filters.append(f"{segment_col} = '{segments[0]}'")

    return QueryIntent(
        table=main_table,
        operation=operation,
        columns=columns,
        filters=filters,
        order_by=order_by,
        limit=limit,
        skip_limit=False,
        joins=plan.get("required_joins") or [],
        group_by=group_by,
        aggregation=aggregation,
    )


def parse_intent(user_prompt: str, schema_catalog: list[dict] | None = None) -> QueryIntent:
    """Parse a natural language prompt into a QueryIntent fallback compiler."""
    # Fast-path deterministic handler for schema exploration / metadata requests.
    clean_prompt = user_prompt.lower().strip()
    schema_exploration_patterns = [
        r"show\s+all\s+tas?bl(e|es)?",
        r"show\s+tas?bl(e|es)?",
        r"list\s+tas?bl(e|es)?",
        r"fetch\s+(all\s+)?(the\s+)?tas?bl(e|es)?",
        r"get\s+(all\s+)?(the\s+)?tas?bl(e|es)?",
        r"what\s+tas?bl(e|es)?\s+(do\s+we\s+have|exist)",
        r"show\s+schema",
        r"list\s+schema",
        r"\btasbles\b",
        r"\btabels\b",
    ]

    if any(re.search(pat, clean_prompt) for pat in schema_exploration_patterns):
        sql = "SELECT name AS table_name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
        return QueryIntent(
            table="sqlite_master",
            operation="SELECT",
            columns=[],
            filters=[],
            raw_override=sql,
            skip_limit=True,
        )

    pipeline = NLUPipeline(schema_catalog or [])
    nlu_res = pipeline.process(user_prompt)
    return compile_nlu_plan_to_intent(nlu_res["query_plan"], schema_catalog)


def classify_visualization(prompt: str) -> dict:
    """Return a minimal visualization manifest based on visualization intent."""
    prompt_lower = prompt.lower()
    
    # Preferred view mappings
    if any(w in prompt_lower for w in ["pie chart", "pie", "donut", "percentage"]):
        return {"preferred_view": "pie_chart", "chart_type": "pie_chart", "x_axis": "category_name", "y_axis": "total_value"}
    if any(w in prompt_lower for w in ["line chart", "trend", "over time", "time series"]):
        return {"preferred_view": "line_chart", "chart_type": "line_chart", "x_axis": "order_date", "y_axis": "total_value"}
    if any(w in prompt_lower for w in ["bar chart", "bar", "compare", "comparison"]):
        return {"preferred_view": "bar_chart", "chart_type": "bar_chart", "x_axis": "full_name", "y_axis": "total_value"}
    if "scatter" in prompt_lower:
        return {"preferred_view": "scatter_plot", "chart_type": "scatter_plot", "x_axis": "price", "y_axis": "total_amount"}
    if "heatmap" in prompt_lower:
        return {"preferred_view": "heatmap", "chart_type": "heatmap", "x_axis": "city", "y_axis": "category_name"}
    if "area" in prompt_lower:
        return {"preferred_view": "area_chart", "chart_type": "area_chart", "x_axis": "order_date", "y_axis": "total_value"}

    return {"preferred_view": "table", "chart_type": "table", "x_axis": None, "y_axis": None}


def route_user_input(user_prompt: str) -> dict:
    """Route user input to either fast-path (deterministic regex) or slow-path (NLU / LLM)."""
    clean_input = user_prompt.strip().lower()
    
    # 1. Check Fast-Path (Deterministic Regex)
    if "table" in clean_input and ("show" in clean_input or "list" in clean_input):
        return {
            "route": "fast_path",
            "sql": "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%';"
        }
        
    # 2. Slow-Path Fallback (Force NLU Processing)
    return {
        "route": "slow_path",
        "raw_prompt": user_prompt
    }

