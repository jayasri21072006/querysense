"""Pydantic response models for the QuerySense gateway.

Typed response models ensure the API contract is explicit and documented.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class SchemaResponse(BaseModel):
    """Response from schema discovery endpoints."""

    status: str = "success"
    table_count: int = 0
    tables: list[dict[str, Any]] = Field(default_factory=list)
    table_names: list[str] = Field(default_factory=list)
    schema_catalog: list[dict[str, Any]] = Field(default_factory=list)
    schema_signature: str = ""
    relationships: list[dict[str, Any]] = Field(default_factory=list)
    database_name: str = ""


class QueryResponse(BaseModel):
    """Response from the natural-language query endpoint."""

    compiled_sql: str = ""
    sql_query: str = ""
    data: list[dict[str, Any]] = Field(default_factory=list)
    status: str = "success"
    skip_limit: bool = False
    row_count: int | None = None
    total_count: int | None = None
    message: str = ""
    available_tables: list[dict[str, Any]] | None = None
    schema_catalog: list[dict[str, Any]] | None = None
    table_count: int | None = None
    tables: list[dict[str, Any]] | None = None
    table_names: list[str] | None = None
    relationships: list[dict[str, Any]] | None = None
    show_visualization: bool = False
    visualization: dict[str, Any] | None = None
    chart_spec: dict[str, Any] | None = None
    view_type: str = "table"
    result_title: str | None = None
    thought_process: str | None = None
    human_summary: str | None = None
    render_manifest: dict[str, Any] | None = None
    insight_summary: str | None = None
    requires_confirmation: bool = False
    response_mode: str | None = None
    planner_steps: list[dict[str, str]] | None = None
    cached: bool = False
    cache_similarity: float | None = None


class HealthResponse(BaseModel):
    """Response from the health check endpoint."""

    status: str = "healthy"
    version: str = ""
    uptime_seconds: float = 0.0
    circuit_breaker_state: str = "UNKNOWN"
    cache_entries: int = 0
    schema_cache_entries: int = 0


class ErrorResponse(BaseModel):
    """Structured error response returned by the error handler middleware."""

    error: str
    error_code: str
    detail: str | None = None
    request_id: str = ""
