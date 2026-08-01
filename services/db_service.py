import os
import time
import json
import re
from typing import List, Dict, Tuple
import sqlitecloud
from services.visualization_service import VisualizationService
from services.logger_service import AuditLogger
from services.profiler_service import QueryProfiler

# Initialize a VisualizationService instance (reuse model config)
_visualization_service = VisualizationService(
    model_name=os.getenv("VISUALIZATION_MODEL", "gemini-2.5-flash"),
    api_key=os.getenv("GOOGLE_API_KEY")
)

async def get_schema_context(conn) -> str:
    """Return a formatted schema description for AI translation.
    The function reads sqlite_master and returns a string of '- table: CREATE...' lines.
    """
    cursor = conn.execute(
        "SELECT name, sql FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )
    rows = cursor.fetchall()
    if not rows:
        return ""
    return "\n".join(f"- {name}: {sql}" for name, sql in rows)


async def get_table_catalog(conn) -> List[Dict]:
    """Return table metadata for UI display and prompt context.

    The catalog intentionally excludes sample rows so the frontend only sees
    structural metadata instead of live customer data.
    """
    cursor = conn.execute(
        "SELECT name, sql FROM sqlite_master "
        "WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    )
    rows = cursor.fetchall()
    catalog: List[Dict] = []
    for name, ddl in rows:
        info_cursor = conn.execute(f"PRAGMA table_info({name})")
        columns = [
            {
                "name": col[1],
                "type": col[2],
                "not_null": bool(col[3]),
                "default": col[4],
                "primary_key": bool(col[5]),
            }
            for col in info_cursor.fetchall()
        ]
        foreign_keys_cursor = conn.execute(f"PRAGMA foreign_key_list({name})")
        foreign_keys = [
            {
                "id": fk[0],
                "seq": fk[1],
                "table": fk[2],
                "from": fk[3],
                "to": fk[4],
                "on_update": fk[5],
                "on_delete": fk[6],
                "match": fk[7],
            }
            for fk in foreign_keys_cursor.fetchall()
        ]
        index_cursor = conn.execute(f"PRAGMA index_list({name})")
        indexes = []
        for idx in index_cursor.fetchall():
            idx_name = idx[1]
            idx_info = conn.execute(f"PRAGMA index_info({idx_name})").fetchall()
            indexes.append(
                {
                    "name": idx_name,
                    "unique": bool(idx[2]),
                    "origin": idx[3],
                    "partial": bool(idx[4]),
                    "columns": [col[2] for col in idx_info],
                }
            )
        row_count = conn.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0]
        catalog.append(
            {
                "name": name,
                "ddl": ddl,
                "columns": columns,
                "primary_keys": [col["name"] for col in columns if col["primary_key"]],
                "foreign_keys": foreign_keys,
                "indexes": indexes,
                "row_count": row_count,
            }
        )
    return catalog


def _normalize_prompt_tokens(text: str) -> set[str]:
    stopwords = {
        "a", "an", "and", "any", "are", "be", "between", "both", "by", "can", "chart",
        "combine", "count", "data", "database", "db", "display", "for", "from", "give",
        "graph", "group", "how", "in", "join", "list", "me", "my", "on", "order",
        "plot", "show", "table", "tables", "the", "this", "that", "to",
        "what", "which", "with", "without", "of", "people", "person",
    }
    raw_tokens = re.findall(r"[a-z0-9_]+", text.lower())
    synonyms = {
        "analytics": "analysis",
        "analyze": "analysis",
        "analysis": "analysis",
        "trend": "trend",
        "trends": "trend",
        "recent": "date_recent",
        "latest": "date_recent",
        "newest": "date_recent",
        "chart": "chart",
        "graph": "chart",
        "visualise": "visualize",
        "visualize": "visualize",
    }
    normalized = set()
    for token in raw_tokens:
        if token in stopwords:
            continue
        normalized.add(synonyms.get(token, token))
    return normalized


def _table_signals(table: Dict) -> set[str]:
    signals = {table["name"].lower()}
    for column in table.get("columns", []):
        signals.add(column["name"].lower())
        if column.get("type"):
            signals.add(column["type"].lower())
    ddl = table.get("ddl") or ""
    signals.update(re.findall(r"[a-z0-9_]+", ddl.lower()))
    return signals


def rank_relevant_tables(catalog: List[Dict], user_prompt: str, max_tables: int = 5) -> List[Dict]:
    """Return the most relevant tables for the prompt using a lightweight semantic score."""
    prompt_tokens = _normalize_prompt_tokens(user_prompt)
    if not prompt_tokens:
        return catalog[:max_tables]

    scored = []
    for table in catalog:
        table_tokens = _table_signals(table)
        overlap = len(prompt_tokens & table_tokens)
        boost = 0
        table_name = table["name"].lower()
        if table_name in prompt_tokens:
            boost += 4
        if {"join", "combine", "relationship"} & prompt_tokens and table.get("foreign_keys"):
            boost += 2
        if {"date_recent", "trend"} & prompt_tokens and any(
            re.search(r"(date|time|created|updated|month|year|day)", col["name"], re.IGNORECASE)
            for col in table.get("columns", [])
        ):
            boost += 2
        if {"analysis"} & prompt_tokens and any(
            col.get("type", "").upper() in {"INTEGER", "REAL", "NUMERIC", "FLOAT", "DOUBLE"}
            for col in table.get("columns", [])
        ):
            boost += 1
        score = overlap + boost
        scored.append((score, table))

    scored.sort(key=lambda item: (-item[0], item[1]["name"]))
    selected = [table for score, table in scored if score > 0][:max_tables]
    if not selected:
        selected = catalog[:max_tables]
    return selected


async def get_relevant_schema_context(conn, user_prompt: str, max_tables: int = 5) -> Tuple[str, List[Dict]]:
    """Build a compact schema context for only the most relevant tables."""
    catalog = await get_table_catalog(conn)
    selected = rank_relevant_tables(catalog, user_prompt, max_tables=max_tables)
    if not selected:
        return "", []

    context_lines = []
    for table in selected:
        columns = ", ".join(f"{col['name']} {col.get('type') or 'TEXT'}" for col in table.get("columns", []))
        ddl = table.get("ddl") or ""
        relationships = table.get("foreign_keys") or []
        relationship_lines = []
        for fk in relationships:
            relationship_lines.append(
                f"{table['name']}.{fk['from']} -> {fk['table']}.{fk['to']}"
            )
        if ddl:
            context_lines.append(f"- {table['name']}: {ddl}")
        else:
            context_lines.append(f"- {table['name']}: {columns}")
        if relationship_lines:
            context_lines.append(f"  relationships: {', '.join(relationship_lines)}")
    return "\n".join(context_lines), selected

async def check_fk_integrity(conn) -> dict:
    """
    Runs PRAGMA foreign_key_check to surface any orphaned FK references.
    Returns a dict with status and any orphan details found.
    """
    try:
        cursor = conn.execute("PRAGMA foreign_key_check")
        violations = cursor.fetchall()
        if violations:
            return {
                "fk_integrity": "VIOLATED",
                "orphan_count": len(violations),
                "details": [str(v) for v in violations[:5]],  # cap at 5 for payload size
            }
        return {"fk_integrity": "OK", "orphan_count": 0}
    except Exception as e:
        return {"fk_integrity": "UNKNOWN", "error": str(e)}

async def execute_query(conn, sql: str) -> Tuple[List[Dict], Dict]:
    """Execute the given SQL and return results plus a visualization hint.

    Integrations:
    - Wall-clock timing for every execution
    - EXPLAIN QUERY PLAN → PERF_DEGRADATION alert on full-table scans
    - AUDIT_TRAIL log for every query (success or failure)
    - FK orphan check when a JOIN query returns 0 rows
    """
    t_start = time.perf_counter()
    status = "SUCCESS"
    error_detail = None
    results = []
    columns = []

    try:
        cursor = conn.execute(sql)
        
        # Check if rows are returned as dictionaries already or need zip
        rows = cursor.fetchall()
        results = []
        if rows:
            if isinstance(rows[0], dict):
                results = list(rows)
            elif hasattr(rows[0], "keys"):
                results = [dict(row) for row in rows]
            else:
                columns = [desc[0] for desc in cursor.description] if getattr(cursor, 'description', None) else [f"col_{i}" for i in range(len(rows[0]))]
                results = [dict(zip(columns, row)) for row in rows]
    except Exception as e:
        status = "FAILED"
        error_detail = str(e)
        raise
    finally:
        execution_time_ms = (time.perf_counter() - t_start) * 1000

        # ── Performance profiling via EXPLAIN QUERY PLAN ──────────────────
        perf_status = "UNKNOWN"
        explain_details = []
        try:
            plan = conn.execute(f"EXPLAIN QUERY PLAN {sql}").fetchall()
            explain_details = [str(row) for row in plan]
            is_slow = any("SCAN" in str(row) and "INDEX" not in str(row) for row in plan)
            perf_status = "DEGRADED" if is_slow else "OPTIMAL"
            if is_slow:
                # Extract the table name from the first SCAN row for context
                scan_table = ""
                for row in plan:
                    s = str(row)
                    if "SCAN" in s:
                        parts = s.split()
                        try:
                            scan_table = parts[parts.index("SCAN") + 1]
                        except (ValueError, IndexError):
                            pass
                        break
                AuditLogger.log_performance_degradation(
                    sql=sql,
                    execution_time_ms=execution_time_ms,
                    explain_plan=explain_details,
                    table=scan_table,
                )
        except Exception:
            pass  # EXPLAIN not supported for all statement types; non-fatal

        # ── Structured AUDIT_TRAIL entry for every query ──────────────────
        AuditLogger.log_transaction(
            prompt=sql,
            sql=sql,
            row_count=len(results),
            execution_time_ms=execution_time_ms,
            mode="live_cloud_db",
            status=status,
            error_detail=error_detail,
        )

    # ── FK integrity check when a JOIN returns 0 rows (orphan diagnosis) ──
    fk_info = {}
    if len(results) == 0 and "JOIN" in sql.upper():
        fk_info = await check_fk_integrity(conn)

    # ── Visualization hint ────────────────────────────────────────────────
    hint_type = "TABLE"
    if "GROUP BY" in sql.upper() and any(agg in sql.upper() for agg in ["SUM", "COUNT", "AVG", "MAX", "MIN"]):
        hint_type = "BAR"
    for col in columns:
        if "date" in col.lower() and any(num in sql.upper() for num in ["SUM", "AVG", "COUNT"]):
            hint_type = "LINE"
            break
    if "COUNT" in sql.upper() and "GROUP BY" in sql.upper():
        hint_type = "PIE"

    visualization = {
        "type": "TABLE",
        "x_axis": columns[0] if columns else "",
        "y_axis": columns[1] if len(columns) > 1 else "",
        "performance": perf_status,
        **fk_info,
    }
    return results, visualization


async def get_schema_summary(conn) -> str:
    """Fetch all table names, column types, and available lookup filter values.
    Returns a dynamic summary string for tool use context.
    """
    try:
        cursor = conn.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' AND name NOT LIKE '_sqlite%' "
            "ORDER BY name"
        )
        tables = [row[0] for row in cursor.fetchall()]
        summary_parts = []
        for t in tables:
            info_cursor = conn.execute(f"PRAGMA table_info({t})")
            info_rows = info_cursor.fetchall()
            cols = [col[1] for col in info_rows]
            summary_parts.append(f"{t}({', '.join(cols)})")
            text_columns = [col[1] for col in info_rows if (col[2] or "").upper() in {"TEXT", "CHAR", "CLOB", ""}]
            for column_name in text_columns[:2]:
                try:
                    values = [
                        row[0]
                        for row in conn.execute(
                            f'SELECT DISTINCT "{column_name}" FROM "{t}" WHERE "{column_name}" IS NOT NULL LIMIT 5'
                        ).fetchall()
                        if row and row[0] is not None
                    ]
                    if values:
                        summary_parts.append(f"{t}.{column_name}: {', '.join(map(str, values))}")
                except Exception:
                    pass

        summary_str = "Tables: " + ", ".join(summary_parts)

        return summary_str
    except Exception as e:
        return f"Error retrieving schema summary: {str(e)}"
