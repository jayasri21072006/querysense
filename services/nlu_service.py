"""
QuerySense – NLU & Query Planner Service
=========================================
Performs linguistic normalization, entity extraction, synonym dictionary mapping,
date boundaries resolution, conversational memory, and database join graph routing.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any, List, Dict

# Complete synonym mappings from objectives
SYNONYM_DICT: dict[str, str] = {
    "tasbles": "tables",
    "tasble": "table",
    "tabels": "tables",
    "tabel": "table",
    "tabes": "tables",
    "tbls": "tables",
    "tbl": "table",
    "iuser": "user",
    "iusers": "users",
    "buyer": "customers",
    "buyers": "customers",
    "client": "customers",
    "clients": "customers",
    "consumer": "customers",
    "consumers": "customers",
    "purchases": "orders",
    "purchase": "orders",
    "purchased": "ordered",
    "bought": "ordered",
    "sales": "revenue",
    "income": "revenue",
    "earnings": "revenue",
    "products": "items",
    "product": "items",
    "items": "products",
    "item": "products",
    "goods": "inventory",
    "stock": "inventory",
    "inventory": "products",
    "vendor": "suppliers",
    "vendors": "suppliers",
    "company": "suppliers",
    "companies": "suppliers",
    "shipment": "shipments",
    "shipments": "shipments",
    "delivery": "shipments",
    "deliveries": "shipments",
    "storage": "warehouses",
    "warehouse": "warehouses",
    "warehouses": "warehouses",
    "highest": "maximum",
    "largest": "maximum",
    "biggest": "maximum",
    "least": "minimum",
    "lowest": "minimum",
    "expensive": "highest price",
    "cheap": "lowest price",
    "cheapest": "lowest price",
}


COLUMN_SYNONYMS: dict[str, list[str]] = {
    "name": ["full_name", "product_name", "name", "tblname", "colname"],
    "names": ["full_name", "product_name", "name", "tblname", "colname"],
    "user": ["user_id", "full_name", "users"],
    "users": ["user_id", "full_name", "users"],
    "product": ["product_name", "product_id", "products"],
    "products": ["product_name", "product_id", "products"],
    "price": ["price", "amount", "total_amount"],
    "cost": ["price", "amount", "total_amount"],
    "date": ["order_date", "created_at", "timestamp", "last_login"],
    "dates": ["order_date", "created_at", "timestamp", "last_login"],
    "time": ["order_date", "created_at", "timestamp", "last_login"],
    "login": ["last_login"],
    "logins": ["last_login"],
    "country": ["country", "shipping_country"],
    "countries": ["country", "shipping_country"],
    "qty": ["quantity"],
    "quantity": ["quantity"],
    "quantities": ["quantity"],
}


def find_best_matching_column(candidate: str, columns: list[str]) -> str | None:
    """Find the best column match for a fuzzy/misspelled column string candidate."""
    if not candidate or not columns:
        return None

    cand_norm = candidate.lower().strip()
    cand_clean = re.sub(r"[^a-z0-9]", "", cand_norm)
    cand_singular = cand_clean.rstrip("s") if len(cand_clean) > 3 else cand_clean

    # Direct synonym lookup
    if cand_norm in COLUMN_SYNONYMS or cand_singular in COLUMN_SYNONYMS:
        syn_targets = COLUMN_SYNONYMS.get(cand_norm) or COLUMN_SYNONYMS.get(cand_singular, [])
        for target in syn_targets:
            for col in columns:
                if col.lower() == target or target in col.lower():
                    return col

    best_col = None
    best_score = 0.0

    from difflib import SequenceMatcher

    for col in columns:
        col_norm = col.lower().strip()
        col_clean = re.sub(r"[^a-z0-9]", "", col_norm)

        if cand_norm == col_norm or cand_clean == col_clean or cand_singular == col_clean:
            return col

        if (cand_clean and (cand_clean in col_clean or col_clean in cand_clean)) or \
           (cand_singular and (cand_singular in col_clean or col_clean in cand_singular)):
            score = 0.85
        else:
            score = SequenceMatcher(None, cand_clean, col_clean).ratio()

        if score > best_score and score >= 0.35:
            best_score = score
            best_col = col

    return best_col


def extract_sorting_from_prompt(prompt: str, schema_catalog: list[dict], target_tables: list[str]) -> list[dict]:
    """Extract column sorting requirements from prompt, with fuzzy column matching."""
    lower = prompt.lower().strip()
    if not any(k in lower for k in ["sort", "sorted", "order by", "ordered by", "rank by"]):
        return []

    available_columns = []
    columns_to_table = {}
    for table in schema_catalog:
        if not target_tables or table["name"] in target_tables:
            for col in table.get("columns", []):
                col_name = col["name"]
                available_columns.append(col_name)
                columns_to_table[col_name] = table["name"]

    direction = "DESC" if any(d in lower for d in ["desc", "descending", "highest", "largest", "most"]) else "ASC"

    # Match pattern: sort / sorted / order by <candidate>
    match = re.search(
        r"\b(?:sort|sorted|order|ordered|rank)\s+(?:the\s+)?(?:[a-zA-Z0-9_]+\s+)?(?:table|tables\s+)?by\s+([a-zA-Z0-9_\s]+)",
        lower,
    )
    if match:
        raw_candidate = match.group(1).strip()
        matched_col = find_best_matching_column(raw_candidate, available_columns)
        if matched_col:
            tname = columns_to_table.get(matched_col)
            col_ref = f"{tname}.{matched_col}" if tname else matched_col
            return [{"column": col_ref, "direction": direction, "raw": matched_col}]

    # Fallback if user asked "sorted <table_name> tables" without explicit "by <column>"
    if target_tables and available_columns:
        id_col = next(
            (c for c in available_columns if c.lower() in ["id", f"{target_tables[0]}_id"]),
            available_columns[0],
        )
        tname = columns_to_table.get(id_col, target_tables[0])
        return [{"column": f"{tname}.{id_col}", "direction": direction, "raw": id_col}]

    return []

INTENTS = [
    "SHOW_DATA", "COUNT", "SUM", "AVERAGE", "MAXIMUM", "MINIMUM", "TOP_K", "BOTTOM_K",
    "COMPARISON", "TREND", "TIME_SERIES", "PERCENTAGE", "GROUPING", "RANKING", "FILTERING",
    "SEARCH", "JOIN", "ANOMALY", "OUTLIER", "CORRELATION", "VISUALIZATION", "BUSINESS_INSIGHT",
    "UNKNOWN"
]


def resolve_synonyms(text: str) -> str:
    """Normalize the text by replacing words with their synonyms."""
    words = re.findall(r"\b[a-zA-Z_]+\b", text)
    result = text
    for word in words:
        wl = word.lower()
        if wl in SYNONYM_DICT:
            result = re.sub(rf"\b{word}\b", SYNONYM_DICT[wl], result, flags=re.IGNORECASE)
    return result


def _contains_pronoun_reference(text: str) -> bool:
    return bool(re.search(r"\b(them|those|these|it|that|ones|same|previous result|last query|same customer|that one|these ones)\b", text, re.IGNORECASE))


def _rewrite_ambiguous_query(prompt: str, normalized: str, intent: str, entities: dict[str, list[Any]]) -> str:
    lower = normalized.lower()
    if any(term in lower for term in ["most expensive", "highest price", "highest value", "expensive", "costly"]):
        return "Find customers with the highest purchase value."
    if any(term in lower for term in ["who bought", "bought", "purchased", "ordered"]):
        return "Find customers who made purchases."
    if "best products" in lower or "best item" in lower:
        return "Find the top-selling products by revenue."
    if "premium" in lower and ("show" in lower or "display" in lower):
        return "Show premium customers from the previous result."
    if "same" in lower or "previous result" in lower or "last query" in lower:
        return f"Reapply the previous result context to {normalized.strip()}"
    if intent in {"COUNT", "SUM", "AVERAGE", "MAXIMUM", "MINIMUM", "TOP_K", "BOTTOM_K"}:
        return f"{normalized.strip()}"
    if entities.get("price_ranges"):
        return f"Find high-value records matching the requested price range."
    return normalized.strip().rstrip(".")


def parse_date_expression(text: str, base_date: date | None = None) -> dict[str, str | None]:
    """
    Parse date expressions into structured start and end date bounds (YYYY-MM-DD).
    Supported terms: today, yesterday, this week, last week, last month, last quarter,
    this year, last year, Q1/Q2/Q3/Q4, FY2023-2026, past six months, last 30 days,
    between January and March.
    """
    if base_date is None:
        base_date = date.today()

    start_date: date | None = None
    end_date: date | None = None
    expr = text.lower().strip()

    # last 30 days
    if "last 30 days" in expr or "past 30 days" in expr:
        start_date = base_date - timedelta(days=30)
        end_date = base_date
    # past six months
    elif "past six months" in expr or "last 6 months" in expr or "past 6 months" in expr:
        start_date = base_date - timedelta(days=180)
        end_date = base_date
    # today
    elif "today" in expr:
        start_date = base_date
        end_date = base_date
    # yesterday
    elif "yesterday" in expr:
        start_date = base_date - timedelta(days=1)
        end_date = start_date
    # this week
    elif "this week" in expr:
        start_date = base_date - timedelta(days=base_date.weekday())
        end_date = start_date + timedelta(days=6)
    # last week
    elif "last week" in expr:
        this_week_start = base_date - timedelta(days=base_date.weekday())
        start_date = this_week_start - timedelta(days=7)
        end_date = start_date + timedelta(days=6)
    # last month
    elif "last month" in expr:
        first_this_month = base_date.replace(day=1)
        end_date = first_this_month - timedelta(days=1)
        start_date = end_date.replace(day=1)
    # this year
    elif "this year" in expr:
        start_date = date(base_date.year, 1, 1)
        end_date = date(base_date.year, 12, 31)
    # last year
    elif "last year" in expr:
        start_date = date(base_date.year - 1, 1, 1)
        end_date = date(base_date.year - 1, 12, 31)
    # last quarter
    elif "last quarter" in expr:
        current_quarter = (base_date.month - 1) // 3 + 1
        if current_quarter == 1:
            q_year = base_date.year - 1
            q_num = 4
        else:
            q_year = base_date.year
            q_num = current_quarter - 1
        q_starts = {1: (1, 1), 2: (4, 1), 3: (7, 1), 4: (10, 1)}
        q_ends = {1: (3, 31), 2: (6, 30), 3: (9, 30), 4: (12, 31)}
        start_date = date(q_year, q_starts[q_num][0], q_starts[q_num][1])
        end_date = date(q_year, q_ends[q_num][0], q_ends[q_num][1])
    # Quarters (e.g. Q1, Q2, Q3, Q4)
    elif re.search(r"\b(q[1-4])\b", expr):
        q_match = re.search(r"\b(q[1-4])\b", expr)
        q_str = q_match.group(1).upper()
        q_starts = {"Q1": (1, 1), "Q2": (4, 1), "Q3": (7, 1), "Q4": (10, 1)}
        q_ends = {"Q1": (3, 31), "Q2": (6, 30), "Q3": (9, 30), "Q4": (12, 31)}
        yr_match = re.search(r"\b(202\d)\b", expr)
        yr = int(yr_match.group(1)) if yr_match else base_date.year
        start_date = date(yr, q_starts[q_str][0], q_starts[q_str][1])
        end_date = date(yr, q_ends[q_str][0], q_ends[q_str][1])
    # Fiscal years (e.g. FY2025)
    elif re.search(r"\bfy(202\d)\b", expr):
        fy_match = re.search(r"\bfy(202\d)\b", expr)
        yr = int(fy_match.group(1))
        # standard retail fiscal year starting April 1
        start_date = date(yr - 1, 4, 1)
        end_date = date(yr, 3, 31)
    # Months by name
    elif any(m in expr for m in ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]):
        months_map = {
            "january": 1, "february": 2, "march": 3, "april": 4, "may": 5, "june": 6,
            "july": 7, "august": 8, "september": 9, "october": 10, "november": 11, "december": 12
        }
        between_match = re.search(r"between\s+(\w+)\s+and\s+(\w+)", expr)
        if between_match:
            m1 = between_match.group(1)
            m2 = between_match.group(2)
            if m1 in months_map and m2 in months_map:
                yr_match = re.search(r"\b(202\d)\b", expr)
                yr = int(yr_match.group(1)) if yr_match else base_date.year
                start_date = date(yr, months_map[m1], 1)
                last_day = 31 if months_map[m2] in (1, 3, 5, 7, 8, 10, 12) else (30 if months_map[m2] != 2 else 28)
                end_date = date(yr, months_map[m2], last_day)
        else:
            for m_name, m_num in months_map.items():
                if m_name in expr:
                    yr_match = re.search(r"\b(202\d)\b", expr)
                    yr = int(yr_match.group(1)) if yr_match else base_date.year
                    start_date = date(yr, m_num, 1)
                    last_day = 31 if m_num in (1, 3, 5, 7, 8, 10, 12) else (30 if m_num != 2 else 28)
                    end_date = date(yr, m_num, last_day)
                    break

    return {
        "start_date": start_date.isoformat() if start_date else None,
        "end_date": end_date.isoformat() if end_date else None,
        "expression": text,
    }


class SchemaGraph:
    """Builds a graph representation of schema tables and foreign keys to resolve join paths."""

    def __init__(self, schema_catalog: list[dict[str, Any]]):
        self.catalog = schema_catalog
        self.graph: dict[str, list[dict[str, str]]] = {}
        self._build_graph()

    def _build_graph(self):
        for table in self.catalog:
            tname = table["name"]
            if tname not in self.graph:
                self.graph[tname] = []
            for fk in table.get("foreign_keys", []):
                target_table = fk["table"]
                from_col = fk["from"]
                to_col = fk["to"]

                # Bi-directional link representation for path resolution
                self.graph[tname].append({
                    "to": target_table,
                    "condition": f"{tname}.{from_col} = {target_table}.{to_col}"
                })
                if target_table not in self.graph:
                    self.graph[target_table] = []
                self.graph[target_table].append({
                    "to": tname,
                    "condition": f"{target_table}.{to_col} = {tname}.{from_col}"
                })

    def find_shortest_join_path(self, start: str, end: str) -> list[str]:
        """BFS path-finding between tables."""
        if start == end:
            return []
        if start not in self.graph or end not in self.graph:
            return []

        queue = [[(start, None)]]
        visited = {start}

        while queue:
            path = queue.pop(0)
            node = path[-1][0]
            if node == end:
                return [cond for _, cond in path[1:]]

            for neighbor in self.graph.get(node, []):
                n_table = neighbor["to"]
                n_cond = neighbor["condition"]
                if n_table not in visited:
                    visited.add(n_table)
                    new_path = list(path)
                    new_path.append((n_table, n_cond))
                    queue.append(new_path)
        return []

    def get_joins_for_tables(self, tables: list[str]) -> list[str]:
        """Resolve required joins to connect all listed tables."""
        if len(tables) <= 1:
            return []

        resolved_joins: set[str] = set()
        connected_tables: set[str] = {tables[0]}

        # Greedy connector using BFS pathfinding
        for target in tables[1:]:
            if target in connected_tables:
                continue
            shortest_path = None
            for start in connected_tables:
                path = self.find_shortest_join_path(start, target)
                if path:
                    if shortest_path is None or len(path) < len(shortest_path):
                        shortest_path = path
            if shortest_path:
                for cond in shortest_path:
                    resolved_joins.add(cond)
                connected_tables.add(target)

        # Convert condition set to SQL JOIN clauses
        join_statements: list[str] = []
        added_tables = {tables[0]}

        remaining = list(resolved_joins)
        while remaining:
            progress = False
            for cond in list(remaining):
                parts = re.findall(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\b", cond)
                if len(parts) >= 2:
                    t1, t2 = parts[0], parts[2]
                    if t1 in added_tables and t2 not in added_tables:
                        join_statements.append(f"JOIN {t2} ON {cond}")
                        added_tables.add(t2)
                        remaining.remove(cond)
                        progress = True
                        break
                    elif t2 in added_tables and t1 not in added_tables:
                        join_statements.append(f"JOIN {t1} ON {cond}")
                        added_tables.add(t1)
                        remaining.remove(cond)
                        progress = True
                        break
                    elif t1 in added_tables and t2 in added_tables:
                        remaining.remove(cond)
                        progress = True
                        break
            if not progress:
                # Force-join fallback
                cond = remaining.pop(0)
                parts = re.findall(r"\b([a-zA-Z_][a-zA-Z0-9_]*)\b", cond)
                if len(parts) >= 2:
                    t2 = parts[2]
                    join_statements.append(f"JOIN {t2} ON {cond}")
                    added_tables.add(t2)

        return join_statements


def parse_entities_locally(text: str, schema_catalog: list[dict] | None = None) -> dict[str, list[Any]]:
    """Extract known metadata entities from query text using schema context and vocabularies."""
    entities: dict[str, list[Any]] = {
        "customer_names": [],
        "countries": [],
        "cities": [],
        "product_names": [],
        "categories": [],
        "supplier_names": [],
        "warehouse_names": [],
        "dates": [],
        "months": [],
        "quarters": [],
        "years": [],
        "currencies": [],
        "order_status": [],
        "payment_method": [],
        "price_ranges": [],
        "quantities": [],
        "ratings": [],
        "ids": [],
        "customer_segments": [],
    }

    lower = text.lower()

    # Countries
    countries = ["india", "usa", "canada", "germany", "france", "uk", "australia", "japan", "singapore", "brazil", "uae", "italy", "united states", "united kingdom"]
    for c in countries:
        if re.search(rf"\b{c}\b", lower):
            entities["countries"].append(c.title() if c not in ["usa", "uae", "uk"] else c.upper())

    # Cities
    cities = ["new york", "london", "paris", "tokyo", "sydney", "toronto", "mumbai", "delhi", "berlin", "san francisco", "chicago"]
    for city in cities:
        if re.search(rf"\b{city}\b", lower):
            entities["cities"].append(city.title())

    # Currencies
    currencies = ["usd", "inr", "eur", "gbp", "cad", "aud", "dollar", "rupee", "euros"]
    for cur in currencies:
        if re.search(rf"\b{cur}\b", lower):
            entities["currencies"].append(cur.upper())

    # Customer segments and premium logic
    if re.search(r"\bpremium\b", lower):
        entities["customer_segments"].append("premium")
    if re.search(r"\b(expensive|most expensive|highest price|costly)\b", lower):
        entities["price_ranges"].append(["expensive", None])

    # Order Statuses
    statuses = ["pending", "delivered", "cancelled", "returned"]
    for s in statuses:
        if re.search(rf"\b{s}\b", lower):
            entities["order_status"].append(s.title())

    # Payment Methods
    pmethods = ["upi", "credit card", "debit card", "net banking", "paypal"]
    for pm in pmethods:
        if pm in lower:
            entities["payment_method"].append(pm.upper() if pm == "upi" else pm.title())

    # Dates, Months, Quarters, Years
    year_matches = re.findall(r"\b(202\d)\b", text)
    if year_matches:
        entities["years"] = [int(y) for y in year_matches]

    months_list = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]
    for m in months_list:
        if re.search(rf"\b{m}\b", lower):
            entities["months"].append(m.title())

    quarter_matches = re.findall(r"\b(q[1-4])\b", lower)
    if quarter_matches:
        entities["quarters"] = [q.upper() for q in quarter_matches]

    # Rating boundaries
    rating_match = re.search(r"\b([1-5])\s*(?:star|rating)\b", lower)
    if rating_match:
        entities["ratings"].append(float(rating_match.group(1)))

    # Price range boundaries
    price_match = re.search(r"\b(?:between|range)\s+\$?(\d+(?:\.\d+)?)\s*(?:and|to)\s+\$?(\d+(?:\.\d+)?)\b", lower)
    if price_match:
        entities["price_ranges"].append([float(price_match.group(1)), float(price_match.group(2))])
    else:
        price_gt = re.search(r"\b(?:above|greater than|over|>\s*)\$?(\d+(?:\.\d+)?)\b", lower)
        if price_gt:
            entities["price_ranges"].append([float(price_gt.group(1)), None])
        price_lt = re.search(r"\b(?:below|less than|under|<\s*)\$?(\d+(?:\.\d+)?)\b", lower)
        if price_lt:
            entities["price_ranges"].append([None, float(price_lt.group(1))])

    # Quantities
    qty_match = re.search(r"\b(?:quantity|qty)\s*(?:of|is|>=|<=|>|<)?\s*(\d+)\b", lower)
    if qty_match:
        entities["quantities"].append(int(qty_match.group(1)))

    # IDs
    id_matches = re.findall(r"\b(?:id|#)\s*=?\s*(\d+)\b", lower)
    if id_matches:
        entities["ids"] = [int(i) for i in id_matches]

    # Schema-aware Category & Product lookup
    if schema_catalog:
        for table in schema_catalog:
            tname = table["name"].lower()
            if "category" in tname:
                categories = ["electronics", "apparel", "home & kitchen", "sports", "books", "clothing"]
                for cat in categories:
                    if re.search(rf"\b{cat}\b", lower):
                        entities["categories"].append(cat.title())
            if "product" in tname:
                brands = ["nike", "adidas", "sony", "apple", "samsung", "dell", "hp"]
                for b in brands:
                    if re.search(rf"\b{b}\b", lower):
                        entities["product_names"].append(b.title())

    # Names in quotes as customer names candidates
    quotes_matches = re.findall(r"['\"]([^'\"]+)['\"]", text)
    for q in quotes_matches:
        if q.title() not in entities["countries"] and q.title() not in entities["categories"]:
            entities["customer_names"].append(q)

    return entities


class NLUPipeline:
    """Core entry point for NLU understanding and plan formulation."""

    def __init__(self, schema_catalog: list[dict[str, Any]]):
        self.schema = schema_catalog
        self.graph = SchemaGraph(schema_catalog)

    def process(self, prompt: str, history_context: dict | None = None) -> dict[str, Any]:
        """Analyzes prompt to formulate the intermediate query plan."""
        # 1. Resolve synonyms (Synonym Engine)
        normalized = resolve_synonyms(prompt)

        # 2. Extract relative dates
        date_info = parse_date_expression(prompt)

        # 3. Extract entities locally
        entities = parse_entities_locally(normalized, self.schema)

        # 4. Conversational Memory: Pronoun & context continuity resolution
        pronoun_detected = _contains_pronoun_reference(prompt)
        inherited_filters = []
        inherited_tables = []

        if pronoun_detected and history_context:
            prior_turns = history_context.get("prior_turns") or []
            # Find the most recent assistant query
            last_sql = None
            for turn in reversed(prior_turns):
                if turn.get("role") == "assistant_sql" and turn.get("content"):
                    last_sql = turn["content"]
                    break
            
            if last_sql:
                # Extract WHERE clause filters
                where_match = re.search(r"WHERE\s+(.*?)(?:\s+GROUP\s+BY|\s+ORDER\s+BY|\s+LIMIT|\s*$)", last_sql, re.IGNORECASE)
                if where_match:
                    inherited_filters.append(where_match.group(1))

                # Extract FROM and JOIN tables
                tables_found = re.findall(r"\b(?:FROM|JOIN)\s+([a-zA-Z_][a-zA-Z0-9_]*)\b", last_sql, re.IGNORECASE)
                for t in tables_found:
                    if not t.lower() in ["on", "as", "select", "join", "left", "inner"]:
                        inherited_tables.append(t)

        if pronoun_detected and history_context and not inherited_filters:
            inherited_filters.append("1 = 1")

        # 5. Schema Mapping: Resolve tables dynamically from the schema catalog
        tables_in_catalog = [t["name"] for t in self.schema]
        target_tables = []
        
        # Check explicit table names
        for t in tables_in_catalog:
            if re.search(rf"\b{t}\b", normalized.lower()):
                target_tables.append(t)
        
        # Check column-based matches (if column name is mentioned, map to its table)
        for table in self.schema:
            tname = table["name"]
            if tname in target_tables:
                continue
            for col in table.get("columns", []):
                col_name = col["name"].lower()
                if col_name != "id" and re.search(rf"\b{col_name}\b", normalized.lower()):
                    target_tables.append(tname)
                    break

        # Merge with inherited tables from conversation context
        for it in inherited_tables:
            if it in tables_in_catalog and it not in target_tables:
                target_tables.append(it)

        # Fallback to last active table from conversational history if prompt doesn't specify a table
        if not target_tables and history_context:
            last_table = history_context.get("last_table_name")
            if not last_table:
                prior_turns = history_context.get("prior_turns") or []
                for turn in reversed(prior_turns):
                    content = turn.get("content", "")
                    if turn.get("role") == "assistant_sql" and content:
                        m = re.search(r"\bFROM\s+([a-zA-Z_][a-zA-Z0-9_]*)\b", content, re.IGNORECASE)
                        if m and m.group(1).lower() not in ["sqlite_master", "sqlite_schema"]:
                            last_table = m.group(1)
                            break
            if last_table and last_table in tables_in_catalog:
                target_tables.append(last_table)

        # Default mapping logic if still empty
        if not target_tables:
            has_users = "users" in tables_in_catalog
            has_customers = "customers" in tables_in_catalog
            
            if "customer" in normalized.lower() or "buyer" in normalized.lower() or "user" in normalized.lower():
                target_tables.append("customers" if has_customers else ("users" if has_users else "customers"))
            if "product" in normalized.lower() or "item" in normalized.lower() or "category" in normalized.lower():
                target_tables.append("products")
            if "order" in normalized.lower() or "purchase" in normalized.lower() or "revenue" in normalized.lower() or "sales" in normalized.lower():
                target_tables.append("orders")
            if "supplier" in normalized.lower() or "vendor" in normalized.lower():
                target_tables.append("suppliers" if "suppliers" in tables_in_catalog else "supplier")
            if "warehouse" in normalized.lower() or "storage" in normalized.lower():
                target_tables.append("warehouses" if "warehouses" in tables_in_catalog else "warehouse")

        # Clean duplicates
        target_tables = list(set(target_tables))

        # Resolve BFS joins
        joins = []
        if target_tables:
            joins = self.graph.get_joins_for_tables(target_tables)

        # 6. Intent Detection with confidence score (from the 22 intents)
        intent = "SHOW_DATA"
        confidence = 0.50
        lower_prompt = prompt.lower()

        # Score calculations for matching intents
        intent_scores = {it: 0.0 for it in INTENTS}

        if any(term in lower_prompt for term in ["how many", "count", "number of", "total count"]):
            intent_scores["COUNT"] += 0.90
        if any(term in lower_prompt for term in ["sum", "total revenue", "total sales", "total spend", "total amount", "revenue", "sales"]):
            intent_scores["SUM"] += 0.95
        if any(term in lower_prompt for term in ["average", "avg", "mean"]):
            intent_scores["AVERAGE"] += 0.95
        if any(term in lower_prompt for term in ["maximum", "highest", "biggest", "most expensive", "highest price", "top value"]):
            intent_scores["MAXIMUM"] += 0.90
        if any(term in lower_prompt for term in ["minimum", "lowest", "least", "cheapest", "lowest price"]):
            intent_scores["MINIMUM"] += 0.85
        if any(term in lower_prompt for term in ["top ", "first ", "best ", "top-selling", "top selling"]):
            intent_scores["TOP_K"] += 0.90
        if any(term in lower_prompt for term in ["bottom ", "worst ", "lowest "]):
            intent_scores["BOTTOM_K"] += 0.90
        if "trend" in lower_prompt or "growth" in lower_prompt:
            intent_scores["TREND"] += 0.90
        if "time series" in lower_prompt or "over time" in lower_prompt or "monthly" in lower_prompt or "weekly" in lower_prompt:
            intent_scores["TIME_SERIES"] += 0.90
        if "percentage" in lower_prompt or "percent" in lower_prompt or "pct" in lower_prompt or "share" in lower_prompt:
            intent_scores["PERCENTAGE"] += 0.90
        if "group by" in lower_prompt or "grouped by" in lower_prompt:
            intent_scores["GROUPING"] += 0.95
        if "sort" in lower_prompt or "order by" in lower_prompt or "rank" in lower_prompt:
            intent_scores["RANKING"] += 0.90
        if "filter" in lower_prompt or "where" in lower_prompt:
            intent_scores["FILTERING"] += 0.85
        if "search" in lower_prompt or "find" in lower_prompt or "locate" in lower_prompt:
            intent_scores["SEARCH"] += 0.80
        if "join" in lower_prompt or "combine" in lower_prompt or "cross-reference" in lower_prompt:
            intent_scores["JOIN"] += 0.90
        if any(term in lower_prompt for term in ["anomaly", "anomalies", "outlier", "outliers", "unusual", "weird"]):
            intent_scores["ANOMALY"] += 0.90
            intent_scores["OUTLIER"] += 0.90
        if "correlation" in lower_prompt or "correlate" in lower_prompt or "relationship" in lower_prompt or " vs " in lower_prompt:
            intent_scores["CORRELATION"] += 0.90
        if any(term in lower_prompt for term in ["visualize", "chart", "graph", "pie", "bar", "line"]):
            intent_scores["VISUALIZATION"] += 0.95
        if any(term in lower_prompt for term in ["insight", "insights", "observations", "findings", "why", "explain"]):
            intent_scores["BUSINESS_INSIGHT"] += 0.90

        # Find best matching intent
        best_intent = max(intent_scores, key=intent_scores.get)
        if intent_scores[best_intent] > 0.0:
            intent = best_intent
            confidence = intent_scores[best_intent]
        else:
            intent = "SHOW_DATA"
            confidence = 0.50

        # Extract sorting specs using fuzzy column matching
        sorting_specs = extract_sorting_from_prompt(prompt, self.schema, target_tables)

        # 7. Formulate Query Plan
        plan = {
            "intent": intent,
            "entities": entities,
            "filters": [],
            "aggregations": [],
            "grouping": [],
            "sorting": sorting_specs,
            "visualization": "table",
            "required_tables": target_tables,
            "required_joins": list(joins),
        }

        # Check for row entry limits (e.g. "1 st entry", "1st row", "first entry")
        if re.search(r"\b(1\s*st|first|1)\s+(?:entry|row|record)\b", lower_prompt):
            plan["limit"] = 1
            if 1 not in plan["entities"].get("quantities", []):
                plan["entities"].setdefault("quantities", []).append(1)

        # Date filters integration
        if date_info.get("start_date") or date_info.get("end_date"):
            start = date_info["start_date"]
            end = date_info["end_date"]
            date_col = "order_date"
            if target_tables:
                for t in self.schema:
                    if t["name"] in target_tables:
                        for col in t.get("columns", []):
                            if "date" in col["name"].lower():
                                date_col = f"{t['name']}.{col['name']}"
                                break

            if start and end:
                plan["filters"].append(f"{date_col} BETWEEN '{start}' AND '{end}'")
            elif start:
                plan["filters"].append(f"{date_col} >= '{start}'")
            elif end:
                plan["filters"].append(f"{date_col} <= '{end}'")

        # Integrate inherited memory filters
        for inf in inherited_filters:
            if inf not in plan["filters"]:
                plan["filters"].append(inf)

        # Infer grouping & aggregations for intermediate plan
        if intent == "COUNT":
            plan["aggregations"].append("COUNT(*)")
        elif intent == "SUM":
            plan["aggregations"].append("SUM(total_amount)")
        elif intent == "AVERAGE":
            plan["aggregations"].append("AVG(price)")
        elif intent == "MAXIMUM":
            plan["aggregations"].append("MAX(price)")
        elif intent == "MINIMUM":
            plan["aggregations"].append("MIN(price)")

        if "group" in lower_prompt:
            for table in self.schema:
                if table["name"] in target_tables:
                    for col in table.get("columns", []):
                        if col["name"].lower() in ["country", "category_name", "status", "payment_method", "gender"]:
                            plan["grouping"].append(f"{table['name']}.{col['name']}")

        # Map visualization type
        if intent == "VISUALIZATION" or "chart" in lower_prompt or "plot" in lower_prompt:
            if "bar" in lower_prompt:
                plan["visualization"] = "bar_chart"
            elif "line" in lower_prompt:
                plan["visualization"] = "line_chart"
            elif "pie" in lower_prompt:
                plan["visualization"] = "pie_chart"
            elif "area" in lower_prompt:
                plan["visualization"] = "area_chart"
            elif "scatter" in lower_prompt:
                plan["visualization"] = "scatter_plot"
            elif "heatmap" in lower_prompt:
                plan["visualization"] = "heatmap"

        rewritten_query = _rewrite_ambiguous_query(prompt, normalized, intent, entities)
        return {
            "intent": intent,
            "confidence_score": confidence,
            "entities": entities,
            "date_bounds": date_info,
            "query_plan": plan,
            "rewritten_query": rewritten_query,
            "pronoun_detected": pronoun_detected,
        }
