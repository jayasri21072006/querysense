"""
Intent Engine - Rule-Based Natural Language Query Interpreter
=============================================================
Parses user prompts into a structured QueryIntent before SQL generation.
Used as both a guardrail and a fast-path fallback when the AI is unavailable.
"""
import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class QueryIntent:
    """Structured representation of what the user is asking for."""
    table: str
    operation: str
    columns: list[str]
    filters: list[str]
    order_by: Optional[str] = None
    limit: Optional[int] = None
    skip_limit: bool = False
    joins: list[str] = field(default_factory=list)
    group_by: Optional[str] = None
    aggregation: Optional[str] = None
    raw_override: Optional[str] = None

    def to_sql(self) -> str:
        """Render the intent as a valid SQLite SELECT statement."""
        if self.raw_override:
            return self.raw_override.rstrip(";") + ";"

        if self.operation == "COUNT":
            select_clause = "SELECT COUNT(*)"
        elif self.aggregation and self.group_by:
            select_clause = f"SELECT {self.group_by}, {self.aggregation}"
        elif self.columns:
            select_clause = "SELECT " + ", ".join(self.columns)
        else:
            select_clause = "SELECT *"

        sql = f"{select_clause} FROM {self.table}"

        for join in self.joins:
            sql += f" {join}"

        if self.filters:
            sql += " WHERE " + " AND ".join(self.filters)

        if self.group_by and self.operation == "AGGREGATE":
            sql += f" GROUP BY {self.group_by}"

        if self.order_by:
            sql += f" ORDER BY {self.order_by}"

        if not self.skip_limit and self.limit is not None:
            sql += f" LIMIT {self.limit}"

        return sql.rstrip(";") + ";"


_NO_LIMIT_RE = re.compile(
    r"\b(don'?t\s+limit|no\s+limit|show\s+all|all\s+rows|without\s+limit|"
    r"remove\s+limit|unlimited|fetch\s+all|get\s+all|list\s+all|return\s+all|"
    r"display\s+all|give\s+me\s+all|every\s+row|every\s+record|all\s+records|"
    r"all\s+users|all\s+products|all\s+orders)\b",
    re.IGNORECASE,
)

_TABLE_RE = re.compile(
    r"\b(user|users|customer|customers|"
    r"product|products|item|items|"
    r"order|orders|purchase|purchases|transaction|transactions)\b",
    re.IGNORECASE,
)

_TABLE_MAP = {
    "user": "users",
    "users": "users",
    "customer": "users",
    "customers": "users",
    "product": "products",
    "products": "products",
    "item": "products",
    "items": "products",
    "order": "orders",
    "orders": "orders",
    "purchase": "orders",
    "purchases": "orders",
    "transaction": "orders",
    "transactions": "orders",
}

_COUNT_RE = re.compile(r"\b(how\s+many|count|total\s+number|number\s+of)\b", re.IGNORECASE)

_COUNTRY_RE = re.compile(
    r"\b(from|in|country\s+is|country\s*=)\s+['\"]?([a-zA-Z ]+?)['\"]?\s*(?:\b|$)",
    re.IGNORECASE,
)
_NAME_RE = re.compile(
    r"\b(named?|called|where\s+name\s+(?:is|=))\s+['\"]?([a-zA-Z ]+?)['\"]?\s*(?:\b|$)",
    re.IGNORECASE,
)
_PRICE_GT_RE = re.compile(
    r"(?:"
    r"\b(?:price|cost|amount)\s+(?:above|over|greater\s+than|more\s+than|>)\s*\$?([\d.]+)"
    r"|\b(?:above|over|more\s+than|greater\s+than|>)\s*\$?([\d.]+)\s*(?:dollar|USD)?\b"
    r")",
    re.IGNORECASE,
)
_PRICE_LT_RE = re.compile(
    r"(?:"
    r"\b(?:price|cost|amount)\s+(?:below|under|less\s+than|cheaper\s+than|<)\s*\$?([\d.]+)"
    r"|\b(?:below|under|less\s+than|cheaper\s+than|<)\s*\$?([\d.]+)\s*(?:dollar|USD)?\b"
    r")",
    re.IGNORECASE,
)
_LIMIT_NUM_RE = re.compile(r"\b(?:top|first|limit|only|show me)\s+(\d+)\b", re.IGNORECASE)
_DATE_RE = re.compile(
    r"\b(?:on|after|before|since|ordered?\s+on|placed?\s+on)\s+['\"]?(\d{4}-\d{2}-\d{2})['\"]?",
    re.IGNORECASE,
)

_ORDER_RE = re.compile(
    r"\b(?:sort(?:ed)?\s+by|order(?:ed)?\s+by|ranked\s+by|arrange(?:d)?\s+by)\s+"
    r"(price|cost|name|full_name|country|date|order_date|quantity|id|product_name)"
    r"(?:\s+(asc(?:ending)?|desc(?:ending)?))?",
    re.IGNORECASE,
)

_HIGHEST_RE = re.compile(r"\b(most\s+expensive|highest\s+(?:price|cost)|priciest)\b", re.IGNORECASE)
_CHEAPEST_RE = re.compile(r"\b(cheapest|lowest\s+(?:price|cost)|most\s+affordable)\b", re.IGNORECASE)
_RECENT_RE = re.compile(r"\b(latest|most\s+recent|newest|last)\b.*\border\b", re.IGNORECASE)

_SPEND_RE = re.compile(
    r"\b(total\s+spend|total\s+spent|how\s+much.*spent|spending|revenue)\b",
    re.IGNORECASE,
)
_BOUGHT_RE = re.compile(r"\b(bought|purchased|ordered|placed\s+an?\s+order)\b", re.IGNORECASE)
_JOIN_USER_ORDER_RE = re.compile(
    r"\b(user.{0,20}order|order.{0,20}user|who\s+(bought|ordered|purchased)|customer.{0,20}(bought|ordered))\b",
    re.IGNORECASE,
)
_JOIN_REQUEST_RE = re.compile(
    r"\b(join|joined|combine|combined|merge|merged|together|across|along\s+with|with\s+both|from\s+both)\b",
    re.IGNORECASE,
)

_CHART_RE = re.compile(
    r"\b(pie\s*chart|bar\s*chart|line\s*chart|area\s*chart|scatter\s*plot|scatter|graph|chart|histogram|"
    r"heatmap|plot|visuali[sz]e|visuali[sz]ation|time\s*series|donut|correlation|distribution|grph)\b",
    re.IGNORECASE,
)
_CHART_METRIC_RE = re.compile(r"\b(quantity|price|revenue|sales|spend|cost|amount|orders?)\b", re.IGNORECASE)
_CHART_GROUP_RE = re.compile(
    r"\b(customer|customers|user|users|product|products|item|items|country|countries|category|categories|date)\b",
    re.IGNORECASE,
)

_CHART_GROUP_MAP = {
    "customer": ("u.full_name", "users"),
    "customers": ("u.full_name", "users"),
    "user": ("u.full_name", "users"),
    "users": ("u.full_name", "users"),
    "product": ("p.product_name", "products"),
    "products": ("p.product_name", "products"),
    "item": ("p.product_name", "products"),
    "items": ("p.product_name", "products"),
    "country": ("u.country", "users"),
    "countries": ("u.country", "users"),
    "category": ("p.product_name", "products"),
    "categories": ("p.product_name", "products"),
    "date": ("orders.order_date", "orders"),
}


def parse_intent(user_prompt: str) -> QueryIntent:
    """Parse a natural language prompt into a QueryIntent."""
    p = user_prompt.strip()
    lower = p.lower()

    skip_limit = bool(_NO_LIMIT_RE.search(p))

    explicit_limit: Optional[int] = None
    m = _LIMIT_NUM_RE.search(p)
    if m:
        explicit_limit = int(m.group(1))

    table_match = _TABLE_RE.search(p)
    table = _TABLE_MAP.get(table_match.group(0).lower(), "users") if table_match else "users"
    detected_tables = _detect_tables(p)

    needs_join = bool(_JOIN_USER_ORDER_RE.search(p)) or (
        "user" in lower and ("order" in lower or _BOUGHT_RE.search(lower))
    )
    wants_generic_join = bool(_JOIN_REQUEST_RE.search(p)) and len(detected_tables) >= 2

    if _CHART_RE.search(p):
        return _build_chart_intent(p, lower, skip_limit, explicit_limit)

    if "product" in lower and (_HIGHEST_RE.search(p) or _CHEAPEST_RE.search(p)):
        order_direction = "DESC" if _HIGHEST_RE.search(p) else "ASC"
        return QueryIntent(
            table="products",
            operation="SELECT",
            columns=["id", "product_name", "price"],
            filters=[],
            skip_limit=skip_limit,
            limit=explicit_limit or 10,
            order_by=f"price {order_direction}",
        )

    if _COUNT_RE.search(p):
        intent = QueryIntent(
            table=table,
            operation="COUNT",
            columns=[],
            filters=[],
            skip_limit=True,
        )
        _attach_filters(intent, p)
        if needs_join and table == "users":
            intent.joins = ["JOIN orders ON users.id = orders.user_id"]
        return intent

    if _SPEND_RE.search(p):
        return QueryIntent(
            table="orders",
            operation="AGGREGATE",
            columns=[],
            aggregation="SUM(orders.quantity * p.price) AS total_spend",
            group_by="u.full_name",
            filters=[],
            joins=[
                "JOIN users u ON orders.user_id = u.id",
                "JOIN products p ON orders.product_id = p.id",
            ],
            skip_limit=skip_limit,
            limit=explicit_limit,
        )

    if needs_join or wants_generic_join:
        return _build_join_intent(
            prompt=p,
            lower=lower,
            skip_limit=skip_limit,
            explicit_limit=explicit_limit,
            detected_tables=detected_tables,
            fallback_table=table,
        )

    intent = QueryIntent(
        table=table,
        operation="SELECT",
        columns=[],
        filters=[],
        skip_limit=skip_limit,
        limit=explicit_limit,
        order_by=_extract_order(p, table),
    )
    _attach_filters(intent, p)
    return intent


def _build_chart_intent(prompt: str, lower: str, skip_limit: bool, explicit_limit: Optional[int]) -> QueryIntent:
    """Build an AGGREGATE QueryIntent when the user requests a chart/graph."""
    group_col = "u.full_name"
    group_match = _CHART_GROUP_RE.search(prompt)
    if group_match:
        key = group_match.group(1).lower()
        group_col = _CHART_GROUP_MAP.get(key, ("u.full_name", "users"))[0]

    metric_match = _CHART_METRIC_RE.search(prompt)
    metric_word = metric_match.group(1).lower() if metric_match else "quantity"

    if metric_word in ("price", "cost", "amount", "revenue", "sales", "spend"):
        aggregation = "SUM(orders.quantity * p.price) AS total_value"
    elif metric_word in ("quantity", "order", "orders"):
        aggregation = "SUM(orders.quantity) AS total_quantity"
    else:
        aggregation = "COUNT(*) AS record_count"

    joins = [
        "JOIN users u ON orders.user_id = u.id",
        "JOIN products p ON orders.product_id = p.id",
    ]

    order_col = aggregation.split(" AS ")[1] if " AS " in aggregation else "total_quantity"

    return QueryIntent(
        table="orders",
        operation="AGGREGATE",
        columns=[],
        aggregation=aggregation,
        group_by=group_col,
        filters=[],
        joins=joins,
        skip_limit=skip_limit,
        limit=explicit_limit,
        order_by=f"{order_col} DESC",
    )


def _detect_tables(prompt: str) -> list[str]:
    """Return a de-duplicated list of canonical table names mentioned in the prompt."""
    seen: list[str] = []
    for match in _TABLE_RE.finditer(prompt):
        canonical = _TABLE_MAP.get(match.group(0).lower())
        if canonical and canonical not in seen:
            seen.append(canonical)
    return seen


def _build_join_intent(
    *,
    prompt: str,
    lower: str,
    skip_limit: bool,
    explicit_limit: Optional[int],
    detected_tables: list[str],
    fallback_table: str,
) -> QueryIntent:
    """Build a safe join query for the small relational model in this app."""
    tables = set(detected_tables)

    if {"users", "orders", "products"}.issubset(tables):
        return QueryIntent(
            table="users u",
            operation="SELECT",
            columns=["u.full_name", "o.order_date", "o.quantity", "p.product_name", "p.price"],
            filters=[],
            joins=[
                "JOIN orders o ON u.id = o.user_id",
                "JOIN products p ON p.id = o.product_id",
            ],
            skip_limit=skip_limit,
            limit=explicit_limit,
            order_by=_extract_order(prompt, fallback_table),
        )

    if {"users", "orders"}.issubset(tables):
        columns = ["u.full_name", "o.order_date", "o.quantity"]
        joins = ["JOIN orders o ON u.id = o.user_id"]
        if "product" in lower or "item" in lower or "purchase" in lower:
            columns.append("p.product_name")
            joins.append("JOIN products p ON p.id = o.product_id")
        return QueryIntent(
            table="users u",
            operation="SELECT",
            columns=columns,
            filters=[],
            joins=joins,
            skip_limit=skip_limit,
            limit=explicit_limit,
            order_by=_extract_order(prompt, fallback_table),
        )

    if {"orders", "products"}.issubset(tables):
        return QueryIntent(
            table="orders o",
            operation="SELECT",
            columns=["o.id AS order_id", "o.order_date", "o.quantity", "p.product_name", "p.price"],
            filters=[],
            joins=["JOIN products p ON p.id = o.product_id"],
            skip_limit=skip_limit,
            limit=explicit_limit,
            order_by=_extract_order(prompt, fallback_table),
        )

    if {"users", "products"}.issubset(tables):
        return QueryIntent(
            table="users u",
            operation="SELECT",
            columns=["u.full_name", "u.country", "p.product_name", "p.price", "o.order_date", "o.quantity"],
            filters=[],
            joins=[
                "JOIN orders o ON u.id = o.user_id",
                "JOIN products p ON p.id = o.product_id",
            ],
            skip_limit=skip_limit,
            limit=explicit_limit,
            order_by=_extract_order(prompt, fallback_table),
        )

    return QueryIntent(
        table=fallback_table,
        operation="SELECT",
        columns=[],
        filters=[],
        skip_limit=skip_limit,
        limit=explicit_limit,
        order_by=_extract_order(prompt, fallback_table),
    )


def _attach_filters(intent: QueryIntent, prompt: str):
    """Detect and append WHERE clause fragments to an intent."""
    m = _COUNTRY_RE.search(prompt)
    if m:
        country_candidate = m.group(2).strip()
        if country_candidate.lower() not in {
            "my",
            "db",
            "database",
            "table",
            "users",
            "products",
            "orders",
            "all",
            "the",
            "a",
            "an",
            "here",
            "scratch",
            "now",
            "today",
            "yesterday",
            "my db",
            "the database",
            "the table",
        }:
            intent.filters.append(f"country = '{country_candidate.title()}'")

    m = _NAME_RE.search(prompt)
    if m:
        name = m.group(2).strip()
        intent.filters.append(f"full_name LIKE '%{name}%'")

    m = _PRICE_GT_RE.search(prompt)
    if m:
        val = m.group(1) or m.group(2)
        intent.filters.append(f"price > {val}")

    m = _PRICE_LT_RE.search(prompt)
    if m:
        val = m.group(1) or m.group(2)
        intent.filters.append(f"price < {val}")

    m = _DATE_RE.search(prompt)
    if m:
        intent.filters.append(f"order_date = '{m.group(1)}'")


def _extract_order(prompt: str, table: str) -> Optional[str]:
    """Return an ORDER BY fragment from the prompt, or None."""
    if _HIGHEST_RE.search(prompt):
        return "price DESC"
    if _CHEAPEST_RE.search(prompt):
        return "price ASC"
    if _RECENT_RE.search(prompt):
        return "order_date DESC"

    m = _ORDER_RE.search(prompt)
    if not m:
        return None

    col = m.group(1).lower()
    direction = (m.group(2) or "ASC").upper()
    if direction.startswith("DESC"):
        direction = "DESC"
    else:
        direction = "ASC"
    return f"{col} {direction}"


def intent_to_sql(intent: QueryIntent) -> str:
    """Convenience wrapper - convert an intent to a SQL string."""
    return intent.to_sql()


def classify_visualization(prompt: str) -> dict:
    """Return a minimal visualization manifest for explicit chart requests."""
    prompt_lower = prompt.lower()

    if any(word in prompt_lower for word in ["pie chart", "pie", "donut", "percentage distribution", "distribution share"]):
        x_axis = "full_name"
        if "product" in prompt_lower:
            x_axis = "product_name"
        elif "country" in prompt_lower:
            x_axis = "country"
        y_axis = "total_quantity"
        if "sales" in prompt_lower or "revenue" in prompt_lower or "spend" in prompt_lower:
            y_axis = "total_value"
        elif "price" in prompt_lower:
            y_axis = "total_value"
        return {"preferred_view": "pie_chart", "chart_type": "pie_chart", "x_axis": x_axis, "y_axis": y_axis}

    if any(word in prompt_lower for word in ["bar chart", "category comparison", "compare", "comparison", "breakdown", "top ", "rank"]):
        x_axis = "full_name"
        if "product" in prompt_lower:
            x_axis = "product_name"
        elif "country" in prompt_lower:
            x_axis = "country"
        y_axis = "total_quantity"
        if "sales" in prompt_lower or "revenue" in prompt_lower or "spend" in prompt_lower:
            y_axis = "total_value"
        return {"preferred_view": "bar_chart", "chart_type": "bar_chart", "x_axis": x_axis, "y_axis": y_axis}

    if any(word in prompt_lower for word in ["line chart", "trend over time", "time series", "trend", "graph", "grph", "plot"]):
        x_axis = "order_date"
        y_axis = "total_quantity"
        if "sales" in prompt_lower or "revenue" in prompt_lower or "spend" in prompt_lower:
            y_axis = "total_value"
        return {"preferred_view": "line_chart", "chart_type": "line_chart", "x_axis": x_axis, "y_axis": y_axis}

    if any(word in prompt_lower for word in ["area chart", "area", "cumulative"]):
        x_axis = "order_date"
        y_axis = "total_quantity"
        if "sales" in prompt_lower or "revenue" in prompt_lower or "spend" in prompt_lower:
            y_axis = "total_value"
        return {"preferred_view": "area_chart", "chart_type": "area_chart", "x_axis": x_axis, "y_axis": y_axis}

    if any(word in prompt_lower for word in ["scatter plot", "correlation", "scatter"]):
        return {"preferred_view": "scatter_plot", "chart_type": "scatter_plot", "x_axis": "value_x", "y_axis": "value_y"}

    if any(word in prompt_lower for word in ["histogram", "distribution", "frequency"]):
        return {"preferred_view": "histogram", "chart_type": "histogram", "x_axis": "value", "y_axis": "count"}

    if "heatmap" in prompt_lower:
        return {"preferred_view": "heatmap", "chart_type": "heatmap", "x_axis": "category_x", "y_axis": "category_y"}

    if any(word in prompt_lower for word in ["trend", "change", "over time", "growth", "series", "timeline", "historical"]):
        x_axis = "order_date"
        y_axis = "value"
        if "sales" in prompt_lower or "revenue" in prompt_lower:
            y_axis = "total_spend"
        elif "quantity" in prompt_lower:
            y_axis = "quantity"
        elif "price" in prompt_lower:
            y_axis = "price"
        return {"preferred_view": "line_chart", "chart_type": "line_chart", "x_axis": x_axis, "y_axis": y_axis}

    if any(word in prompt_lower for word in ["compare", "rank", "most", "least", "group", "vs", "versus", "by"]):
        x_axis = "category"
        if "product" in prompt_lower:
            x_axis = "product_name"
        elif "country" in prompt_lower:
            x_axis = "country"
        elif "user" in prompt_lower or "customer" in prompt_lower:
            x_axis = "full_name"

        y_axis = "value"
        if "sales" in prompt_lower or "revenue" in prompt_lower or "spend" in prompt_lower:
            y_axis = "total_spend"
        elif "quantity" in prompt_lower:
            y_axis = "quantity"
        elif "price" in prompt_lower:
            y_axis = "price"
        return {"preferred_view": "bar_chart", "chart_type": "bar_chart", "x_axis": x_axis, "y_axis": y_axis}

    if any(word in prompt_lower for word in ["total", "count", "average", "avg", "sum", "mean", "how many", "number of", "kpi", "kpi card"]):
        return {"preferred_view": "kpi_card", "chart_type": "kpi_card", "x_axis": None, "y_axis": None}

    return {"preferred_view": "table", "chart_type": "table", "x_axis": None, "y_axis": None}
