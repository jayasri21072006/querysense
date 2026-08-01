from __future__ import annotations

import math
import re
from statistics import mean
from typing import Any


_SCHEMA_PATTERNS = re.compile(
    r"\b(what tables|table structure|show structure|describe columns|columns?|relationships?|schema|"
    r"catalog|metadata|what exists|available tables|show tables|show table|list tables|list table|"
    r"fetch tables|fetch table|fetch all tables|fetch all table|fetch tasbles|fetch all tasbles|fetch all the tasbles|"
    r"show all tables|show all tasbles|show me the tables|show me the columns|what columns|which tables|table names|"
    r"tables names|table info|database tables|list columns|show columns|table details|tables details|"
    r"show full|show details|show schema|list schema|tasbles|tabels|tbls)\b",
    re.IGNORECASE,
)

_SCHEMA_INTENT_PATTERNS = re.compile(
    r"\b(table|tables|column|columns|schema|structure|details|metadata|tasbles|tabels|tbls)\b",
    re.IGNORECASE,
)

_SCHEMA_ACTION_PATTERNS = re.compile(
    r"\b(show|list|describe|inspect|view|find|what|which|fetch|get)\b",
    re.IGNORECASE,
)

_DATA_QUERY_PATTERNS = re.compile(
    r"\b(count|sum|total|avg|average|join|where|group|order by|sorted|sort|rank|having|limit|top|most|least|highest|lowest|filter|compare|trend|row|rows|record|records|data|entry|entries|first|last|1st|2nd|3rd|sample|example|st|nd|rd|th)\b",
    re.IGNORECASE,
)

_WRITE_PATTERNS = re.compile(
    r"\b(update|insert|delete|upsert|merge|drop|truncate|alter|replace|create table|rename table)\b",
    re.IGNORECASE,
)

_CHART_PATTERNS = re.compile(
    r"\b(chart|graph|plot|visuali[sz]e|visuali[sz]ation|pie\s*chart|bar\s*chart|line\s*chart|"
    r"area\s*chart|scatter|scatter\s*plot|histogram|heatmap|donut)\b",
    re.IGNORECASE,
)

_ANALYTICS_PATTERNS = re.compile(
    r"\b(analytics?|analysis|analyze|compare|trend|revenue|sales|spend|profit|growth|kpi|rank|top|average|avg|sum|total)\b",
    re.IGNORECASE,
)

_BUSINESS_INSIGHT_PATTERNS = re.compile(
    r"\b(explain|explanation|summarize|summary|why|insight|insights|recommend|recommendation|observations?|findings?)\b",
    re.IGNORECASE,
)


def classify_response_mode(prompt: str) -> str:
    """Classify the request into one of the platform response modes."""
    lower = prompt.lower()
    
    # Direct row retrieval indicators take precedence over schema exploration
    if re.search(r"\b(entry|entries|1st|2nd|3rd|first|last|sample|example|row|rows|record|records|sorted|sort\s+by|order\s+by|\d+\s*(?:st|nd|rd|th))\b", lower):
        return "data_retrieval"

    explicit_table_request = re.search(r"\b(show|display|view|get)\s+(?:the\s+)?([a-zA-Z_][\w]*)\s+table\b", lower)
    if explicit_table_request:
        return "data_retrieval"
    if _SCHEMA_PATTERNS.search(lower) and not _DATA_QUERY_PATTERNS.search(lower):
        return "schema_exploration"
    if _SCHEMA_INTENT_PATTERNS.search(lower) and _SCHEMA_ACTION_PATTERNS.search(lower) and not _DATA_QUERY_PATTERNS.search(lower):
        return "schema_exploration"
    if re.search(r"\b(show|list|display|view|get|fetch)\s+(?:the\s+)?(?:table|tables|columns?|schema|structure|tasbles)\b", lower) and not _DATA_QUERY_PATTERNS.search(lower):
        return "schema_exploration"
    if _WRITE_PATTERNS.search(lower):
        return "data_modification"
    if _CHART_PATTERNS.search(lower):
        return "visualization"
    if _BUSINESS_INSIGHT_PATTERNS.search(lower):
        return "business_insight_generation"
    if _ANALYTICS_PATTERNS.search(lower):
        return "analytics"
    return "data_retrieval"


def detect_chart_type(prompt: str) -> str | None:
    """Map natural language chart intent to a chart type token."""
    lower = prompt.lower()
    if any(phrase in lower for phrase in ["pie chart", "donut", "percentage distribution", "distribution share", "share of"]):
        return "pie_chart"
    if any(phrase in lower for phrase in ["scatter plot", "correlation", "correlat", "relationship between", "vs "]):
        return "scatter_plot"
    if any(phrase in lower for phrase in ["histogram", "distribution", "frequency", "bucket"]):
        return "histogram"
    if any(phrase in lower for phrase in ["area chart", "cumulative", "stacked area"]):
        return "area_chart"
    if any(phrase in lower for phrase in ["line chart", "trend over time", "time series", "trend", "over time", "growth over time", "monthly", "daily", "weekly"]):
        return "line_chart"
    if any(phrase in lower for phrase in ["bar chart", "category comparison", "compare", "comparison", "breakdown", "top ", "rank", "group by"]):
        return "bar_chart"
    if "heatmap" in lower:
        return "heatmap"
    return None


def requires_confirmation(prompt: str) -> bool:
    """Return True when the request would mutate data and should be gated."""
    return bool(_WRITE_PATTERNS.search(prompt))


def build_planner_steps(
    *,
    response_mode: str,
    chart_type: str | None,
    schema_available: bool,
    requires_confirmation_step: bool = False,
) -> list[dict[str, str]]:
    """Build a user-facing step list for the planner."""
    steps: list[dict[str, str]] = [
        {"step": "Understand request", "status": "completed"},
    ]

    if schema_available:
        steps.append({"step": "Discover schema", "status": "completed"})
    else:
        steps.append({"step": "Discover schema", "status": "in_progress"})

    if response_mode == "schema_exploration":
        steps.append({"step": "Return discovered structure", "status": "pending"})
        return steps

    if response_mode == "data_modification":
        steps.append({"step": "Prepare write plan", "status": "completed" if requires_confirmation_step else "pending"})
        steps.append({"step": "Wait for confirmation", "status": "in_progress" if requires_confirmation_step else "pending"})
        return steps

    steps.extend(
        [
            {"step": "Generate SQL", "status": "completed"},
            {"step": "Execute query", "status": "completed"},
            {"step": "Analyze results", "status": "completed"},
        ]
    )

    if chart_type:
        steps.append({"step": "Generate chart spec", "status": "completed"})

    if response_mode == "business_insight_generation":
        steps.append({"step": "Produce explanation", "status": "completed"})
    elif response_mode == "visualization":
        steps.append({"step": "Render visualization", "status": "completed"})
    else:
        steps.append({"step": "Return answer", "status": "completed"})

    return steps


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _coerce_float(value: Any) -> float | None:
    if _is_number(value):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return None
    return None


def _looks_like_date_key(key: str) -> bool:
    lower = key.lower()
    return any(token in lower for token in ["date", "time", "month", "year", "week", "day", "period"])


def _categorical_keys(sample_row: dict[str, Any]) -> list[str]:
    return [key for key, value in sample_row.items() if not _is_number(value)]


def _numeric_keys(sample_row: dict[str, Any]) -> list[str]:
    keys = []
    for key, value in sample_row.items():
        if _is_number(value) or _coerce_float(value) is not None:
            keys.append(key)
    return keys


def _pick_chart_keys(chart_type: str, data: list[dict[str, Any]]) -> dict[str, str | None]:
    if not data:
        return {"x_key": None, "y_key": None, "value_key": None, "label_key": None}

    sample = data[0]
    
    def is_id(k: str) -> bool:
        return k.lower() == "id" or k.lower().endswith("_id")

    all_cat = _categorical_keys(sample)
    all_num = _numeric_keys(sample)
    
    cat_no_id = [k for k in all_cat if not is_id(k)]
    num_no_id = [k for k in all_num if not is_id(k)]
    
    categorical = cat_no_id if cat_no_id else all_cat
    numeric = num_no_id if num_no_id else all_num
    
    date_like = [key for key in sample.keys() if _looks_like_date_key(key)]

    if chart_type in {"line_chart", "area_chart"}:
        x_key = date_like[0] if date_like else (categorical[0] if categorical else next(iter(sample.keys())))
        y_key = numeric[0] if numeric else next((key for key in sample.keys() if key != x_key), None)
        return {"x_key": x_key, "y_key": y_key, "value_key": y_key, "label_key": None}

    if chart_type == "bar_chart":
        x_key = categorical[0] if categorical else next(iter(sample.keys()))
        y_key = numeric[0] if numeric else next((key for key in sample.keys() if key != x_key), None)
        return {"x_key": x_key, "y_key": y_key, "value_key": y_key, "label_key": None}

    if chart_type == "pie_chart":
        label_key = categorical[0] if categorical else next(iter(sample.keys()))
        value_key = numeric[0] if numeric else next((key for key in sample.keys() if key != label_key), None)
        return {"x_key": label_key, "y_key": value_key, "value_key": value_key, "label_key": label_key}

    if chart_type == "scatter_plot":
        x_key = numeric[0] if numeric else (categorical[0] if categorical else next(iter(sample.keys())))
        y_key = numeric[1] if len(numeric) > 1 else next((key for key in sample.keys() if key != x_key), None)
        return {"x_key": x_key, "y_key": y_key, "value_key": y_key, "label_key": None}

    if chart_type == "histogram":
        value_key = numeric[0] if numeric else next(iter(sample.keys()))
        return {"x_key": value_key, "y_key": None, "value_key": value_key, "label_key": None}

    if chart_type == "heatmap":
        x_key = categorical[0] if categorical else next(iter(sample.keys()))
        y_key = categorical[1] if len(categorical) > 1 else next((key for key in sample.keys() if key != x_key), None)
        value_key = numeric[0] if numeric else next((key for key in sample.keys() if key not in {x_key, y_key}), None)
        return {"x_key": x_key, "y_key": y_key, "value_key": value_key, "label_key": None}

    return {"x_key": None, "y_key": None, "value_key": None, "label_key": None}


def _infer_default_chart_type(data: list[dict[str, Any]]) -> str | None:
    if not data:
        return None

    sample = data[0]
    categorical = _categorical_keys(sample)
    numeric = _numeric_keys(sample)
    date_like = [key for key in sample.keys() if _looks_like_date_key(key)]

    if date_like and numeric:
        return "line_chart"
    if len(numeric) >= 2:
        return "scatter_plot"
    if categorical and numeric:
        return "bar_chart"
    if numeric:
        return "histogram"
    if categorical:
        return "bar_chart"
    return "table"


def build_chart_spec(
    *,
    prompt: str,
    data: list[dict[str, Any]],
    sql: str,
    chart_type: str | None = None,
) -> dict[str, Any] | None:
    """Create structured chart JSON from actual query results."""
    if not data:
        return None

    selected_chart = chart_type or detect_chart_type(prompt)
    if not selected_chart:
        selected_chart = _infer_default_chart_type(data)
    if not selected_chart or selected_chart == "table":
        return None

    key_map = _pick_chart_keys(selected_chart, data)
    if not key_map["x_key"] and not key_map["value_key"]:
        return None

    title = prompt.strip().rstrip(".")
    if len(title) > 96:
        title = f"{title[:93]}..."

    return {
        "type": selected_chart,
        "title": title,
        "description": f"{selected_chart.replace('_', ' ').title()} built from live query results.",
        "data": data,
        "x_key": key_map["x_key"],
        "y_key": key_map["y_key"],
        "value_key": key_map["value_key"],
        "label_key": key_map["label_key"],
        "source_sql": sql,
        "point_count": len(data),
    }


def build_insight_summary(
    *,
    prompt: str,
    data: list[dict[str, Any]],
    chart_spec: dict[str, Any] | None = None,
) -> str:
    """Generate a deterministic insight summary from actual query results."""
    if not data:
        return "No rows matched the request."

    row_count = len(data)
    prompt_lower = prompt.lower()
    chart_type = (chart_spec or {}).get("type")

    if chart_type in {"bar_chart", "pie_chart", "line_chart", "area_chart"}:
        x_key = (chart_spec or {}).get("x_key")
        y_key = (chart_spec or {}).get("y_key") or (chart_spec or {}).get("value_key")
        if x_key and y_key:
            sorted_rows = sorted(
                data,
                key=lambda row: _coerce_float(row.get(y_key)) if _coerce_float(row.get(y_key)) is not None else -math.inf,
                reverse=True,
            )
            top = sorted_rows[0]
            top_value = _coerce_float(top.get(y_key))
            label = top.get(x_key)
            if top_value is not None:
                return f"{row_count} rows returned. Highest {y_key} is {top_value:g} for {label}."

    if chart_type == "scatter_plot":
        x_key = (chart_spec or {}).get("x_key")
        y_key = (chart_spec or {}).get("y_key")
        if x_key and y_key:
            xs = [_coerce_float(row.get(x_key)) for row in data]
            ys = [_coerce_float(row.get(y_key)) for row in data]
            pairs = [(x, y) for x, y in zip(xs, ys) if x is not None and y is not None]
            if len(pairs) >= 2:
                mean_x = mean(x for x, _ in pairs)
                mean_y = mean(y for _, y in pairs)
                numerator = sum((x - mean_x) * (y - mean_y) for x, y in pairs)
                denom_x = math.sqrt(sum((x - mean_x) ** 2 for x, _ in pairs))
                denom_y = math.sqrt(sum((y - mean_y) ** 2 for _, y in pairs))
                if denom_x and denom_y:
                    corr = numerator / (denom_x * denom_y)
                    if corr >= 0.7:
                        strength = "strong positive"
                    elif corr <= -0.7:
                        strength = "strong negative"
                    elif corr >= 0.3:
                        strength = "moderate positive"
                    elif corr <= -0.3:
                        strength = "moderate negative"
                    else:
                        strength = "weak"
                    return f"{row_count} points returned. The relationship looks {strength} (correlation {corr:.2f})."

    if "trend" in prompt_lower or "over time" in prompt_lower:
        y_key = (chart_spec or {}).get("y_key") or (chart_spec or {}).get("value_key")
        if y_key:
            first_value = _coerce_float(data[0].get(y_key))
            last_value = _coerce_float(data[-1].get(y_key))
            if first_value is not None and last_value is not None and first_value != 0:
                delta = ((last_value - first_value) / abs(first_value)) * 100
                direction = "increased" if delta >= 0 else "decreased"
                return f"{row_count} rows returned. {y_key} {direction} by {abs(delta):.1f}% from first to last point."

    return f"{row_count} rows returned from the live database."
