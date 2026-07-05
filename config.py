"""Centralized application configuration using Pydantic BaseSettings.

All environment variables are validated and typed at startup.
Import `get_settings()` to access configuration anywhere in the app.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables and .env file."""

    # ── LLM ──────────────────────────────────────────────────────────────
    google_api_key: str = ""
    stable_model: str = "gemini-2.5-flash"
    querysense_enable_autonomous_agent: bool = False

    # ── Database ─────────────────────────────────────────────────────────
    db_connection_string: str = ""
    db_name: str = ""

    # ── Admin / Auth ─────────────────────────────────────────────────────
    admin_api_key: str = ""
    admin_dev_bypass_token: str = "debug123"
    admin_allow_local_bypass: bool = True
    default_api_key: str = "anonymous"
    otp_expiry_seconds: int = 300

    # ── Twilio / SMS ─────────────────────────────────────────────────────
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_phone_number: str = ""
    twilio_messaging_service_sid: str = ""
    sms_dlt_pe_id: str = ""
    sms_dlt_template_id: str = ""

    # ── Caching ──────────────────────────────────────────────────────────
    schema_cache_ttl_seconds: int = 300
    semantic_cache_max_entries: int = 64
    semantic_cache_ttl_seconds: int = 900

    # ── Throttling ───────────────────────────────────────────────────────
    throttle_window_seconds: int = 60
    throttle_threshold: int = 5
    throttle_jail_seconds: int = 300

    # ── Query Safety ─────────────────────────────────────────────────────
    max_row_limit: int = 50

    # ── Application ──────────────────────────────────────────────────────
    app_version: str = "1.0.0"
    debug: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance (singleton)."""
    return Settings()
