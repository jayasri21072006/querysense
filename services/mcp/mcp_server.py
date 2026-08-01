from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import sqlite3
import os

mcp_router = APIRouter(prefix="/api/mcp", tags=["mcp"])

class MCPRequest(BaseModel):
    method: str
    params: Optional[Dict[str, Any]] = None
    id: Optional[int] = 1

class MCPResponse(BaseModel):
    jsonrpc: str = "2.0"
    result: Optional[Any] = None
    error: Optional[Dict[str, Any]] = None
    id: Optional[int] = 1

def get_db_connection(db_path: str = "query_sense.db"):
    if not os.path.exists(db_path):
        # Fallback to local default db name
        db_path = "query_sense.db"
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn

@mcp_router.post("")
async def handle_mcp_request(payload: MCPRequest):
    """
    Model Context Protocol (MCP) HTTP Endpoint.
    Supports tools/list and tools/call methods.
    """
    method = payload.method
    params = payload.params or {}

    if method == "tools/list":
        return MCPResponse(
            result={
                "tools": [
                    {
                        "name": "get_database_schema",
                        "description": "Returns the tables, columns, and DDL of the active database.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {}
                        }
                    },
                    {
                        "name": "execute_sql_query",
                        "description": "Executes a safe, read-only SELECT query on the active database.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "sql": {
                                    "type": "string",
                                    "description": "The SQLite SELECT query to run."
                                }
                            },
                            "required": ["sql"]
                        }
                    }
                ]
            },
            id=payload.id
        )

    elif method == "tools/call":
        tool_name = params.get("name")
        arguments = params.get("arguments", {})

        if tool_name == "get_database_schema":
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute("SELECT name, sql FROM sqlite_master WHERE type='table';")
                tables = [{"name": r["name"], "ddl": r["sql"]} for r in cursor.fetchall()]
                conn.close()
                return MCPResponse(
                    result={
                        "content": [
                            {
                                "type": "text",
                                "text": f"Connected database schema tables:\n{tables}"
                            }
                        ]
                    },
                    id=payload.id
                )
            except Exception as e:
                return MCPResponse(
                    error={"code": -32603, "message": f"Schema retrieval failed: {str(e)}"},
                    id=payload.id
                )

        elif tool_name == "execute_sql_query":
            sql = arguments.get("sql", "")
            # Basic guardrail
            sql_upper = sql.upper()
            if any(term in sql_upper for term in ["INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "TRUNCATE", "REPLACE"]):
                return MCPResponse(
                    error={"code": -32602, "message": "Only read-only SELECT statements are allowed."},
                    id=payload.id
                )
            try:
                conn = get_db_connection()
                cursor = conn.cursor()
                cursor.execute(sql)
                rows = [dict(r) for r in cursor.fetchmany(100)] # cap at 100
                conn.close()
                return MCPResponse(
                    result={
                        "content": [
                            {
                                "type": "text",
                                "text": f"Query Result (first 100 rows):\n{rows}"
                            }
                        ]
                    },
                    id=payload.id
                )
            except Exception as e:
                return MCPResponse(
                    error={"code": -32603, "message": f"Query execution failed: {str(e)}"},
                    id=payload.id
                )
        
        else:
            return MCPResponse(
                error={"code": -32601, "message": f"Unknown tool: {tool_name}"},
                id=payload.id
            )

    else:
        return MCPResponse(
            error={"code": -32601, "message": f"Method not found: {method}"},
            id=payload.id
        )
