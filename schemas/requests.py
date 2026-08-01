"""Pydantic request models for the QuerySense gateway.

Every API endpoint uses a typed model instead of raw `dict` payloads.
This gives automatic validation, clear documentation, and IDE support.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


class ConnectionPayload(BaseModel):
    """Request body for connection validation and schema discovery."""

    connection_url: str | None = Field(
        default=None,
        description="SQLite Cloud connection string.",
    )
    # Accept common aliases for backward compatibility
    db_connection_string: str | None = Field(default=None, alias="dbConnectionString", exclude=True)
    connection_string: str | None = None
    database_connection_string: str | None = None

    database_name: str | None = Field(default=None, alias="databaseName")
    db_name: str | None = None
    username: str | None = Field(default=None, alias="user")
    password: str | None = None
    api_key: str | None = Field(default=None, alias="apiKey")

    model_config = {"populate_by_name": True}

    def resolve_connection_url(self) -> str | None:
        """Return the first non-None connection string from all accepted fields."""
        return (
            self.connection_url
            or self.db_connection_string
            or self.connection_string
            or self.database_connection_string
        )

    def resolve_database_name(self) -> str | None:
        """Return the first non-None database name from all accepted fields."""
        return self.database_name or self.db_name


class QueryPayload(BaseModel):
    """Request body for the natural-language query endpoint."""

    prompt: str = Field(
        ...,
        min_length=1,
        description="The natural language question to translate into SQL.",
    )
    session_id: str = Field(
        default="default",
        description="Session identifier for conversation history.",
    )

    # Connection fields (re-used from ConnectionPayload logic)
    connection_url: str | None = Field(
        default=None,
        description="SQLite Cloud connection string.",
    )
    db_connection_string: str | None = Field(default=None, alias="dbConnectionString", exclude=True)
    connection_string: str | None = None
    database_connection_string: str | None = None
    database_name: str | None = Field(default=None, alias="databaseName")
    db_name: str | None = None
    username: str | None = Field(default=None, alias="user")
    password: str | None = None
    api_key: str | None = Field(default=None, alias="apiKey")

    # Admin
    admin_token: str | None = Field(default=None, alias="adminToken")
    x_admin_token: str | None = Field(default=None, alias="x-admin-token")

    model_config = {"populate_by_name": True}

    def resolve_connection_url(self) -> str | None:
        """Return the first non-None connection string from all accepted fields."""
        return (
            self.connection_url
            or self.db_connection_string
            or self.connection_string
            or self.database_connection_string
        )

    def resolve_database_name(self) -> str | None:
        """Return the first non-None database name from all accepted fields."""
        return self.database_name or self.db_name

    def to_connection_dict(self) -> dict:
        """Build the legacy payload dict for backward-compatible helpers."""
        return {
            "connection_url": self.resolve_connection_url(),
            "database_name": self.resolve_database_name(),
            "username": self.username,
            "password": self.password,
            "api_key": self.api_key,
        }

    def resolve_admin_token(self, header_token: str | None = None) -> str | None:
        """Return the admin token from payload or header."""
        return self.admin_token or self.x_admin_token or header_token


class QueryRequest(QueryPayload):
    """Standardized query request body with support for prompt / user_prompt aliases."""
    
    @property
    def user_prompt(self) -> str:
        return self.prompt


