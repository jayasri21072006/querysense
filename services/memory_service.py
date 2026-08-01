"""
QuerySense – Memory Service (SQLite-backed)
============================================
Persists multi-turn conversation history into query_sense.db
(the chat_conversations table) so that session context survives
server restarts and is segmented by session / user identifier.

Public API
----------
save_context_interaction(session_key, user_prompt, sql, human_summary)
    Persists one interaction turn (user + assistant) into query_sense.db.

get_context_history(session_key, limit=3) -> str
    Returns the last `limit` interactions as a formatted text block:
    "User asked: X -> SQL built: Y -> Summary: Z"

Legacy API (kept for backward compatibility with existing main.py callers)
----------
save_interaction(...)
    Writes to both the in-memory dict (for build_history_context) and to DB.

build_history_context(session_id, ...) -> dict
    Returns {"prior_turns": [...]} used by resolve_grounding_context().

get_context_augmented_prompt(session_id, user_prompt, ...) -> str
    Prepends prior turn text to the raw prompt.
"""

from __future__ import annotations

import json
import os
import re
import sqlite3
from typing import Any


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _db_path(storage_path: str | None = None) -> str:
    """Resolve the absolute path to the SQLite memory database."""
    if storage_path:
        return os.path.abspath(storage_path)
    return os.path.join(os.getcwd(), "query_sense.db")


def _get_conn(storage_path: str | None = None) -> sqlite3.Connection:
    """Open a short-lived connection to the local SQLite database."""
    conn = sqlite3.connect(_db_path(storage_path))
    conn.row_factory = sqlite3.Row
    # Ensure the chat_conversations table exists (idempotent)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS chat_conversations (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            email           TEXT    NOT NULL DEFAULT 'anonymous',
            session_id      TEXT    NOT NULL DEFAULT 'default',
            role            TEXT    NOT NULL CHECK(role IN ('user','assistant')),
            message_content TEXT    NOT NULL,
            generated_sql   TEXT,
            is_steering     INTEGER DEFAULT 0,
            created_at      DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute(
        "CREATE INDEX IF NOT EXISTS idx_chat_email_session "
        "ON chat_conversations(email, session_id)"
    )
    conn.commit()
    return conn


def _parse_session_key(session_key: str) -> tuple[str, str]:
    """
    Split a compound session_key of the form  "email::session_id"
    into its components.  If no "::" separator is present the whole
    string is treated as the session_id and email defaults to 'anonymous'.
    """
    if "::" in session_key:
        parts = session_key.split("::", 1)
        return parts[0] or "anonymous", parts[1] or "default"
    return "anonymous", session_key or "default"


# ---------------------------------------------------------------------------
# New persistent API (Step 2 requirement)
# ---------------------------------------------------------------------------

def save_context_interaction(
    session_key: str,
    user_prompt: str,
    sql: str,
    human_summary: str = "",
    storage_path: str | None = None,
) -> None:
    """
    Persist one full interaction (user turn + assistant turn) into
    query_sense.db.chat_conversations.

    Parameters
    ----------
    session_key   : Either "email::session_id" or just a plain session_id.
    user_prompt   : The raw user message.
    sql           : The generated SQL string.
    human_summary : The AI-produced business-level summary text.
    """
    email, session_id = _parse_session_key(session_key)
    assistant_content = human_summary or sql or ""

    try:
        conn = _get_conn(storage_path)
        conn.execute(
            "INSERT INTO chat_conversations "
            "(email, session_id, role, message_content) VALUES (?, ?, 'user', ?)",
            (email, session_id, user_prompt),
        )
        conn.execute(
            "INSERT INTO chat_conversations "
            "(email, session_id, role, message_content, generated_sql) "
            "VALUES (?, ?, 'assistant', ?, ?)",
            (email, session_id, assistant_content, sql or None),
        )
        conn.commit()
    except Exception as exc:
        print(f"[MemoryService] save_context_interaction failed: {exc}")
    finally:
        try:
            conn.close()
        except Exception:
            pass


def get_context_history(session_key: str, limit: int = 3, storage_path: str | None = None) -> str:
    """
    Retrieve the last `limit` assistant turns for the given session and
    return them as a formatted text block suitable for injection into the
    Gemini system prompt.

    Format of each line:
        User asked: <prompt> -> SQL built: <sql> -> Summary: <summary>

    Returns an empty string when no history exists.
    """
    email, session_id = _parse_session_key(session_key)

    try:
        conn = _get_conn(storage_path)
        rows = conn.execute(
            """
            SELECT u.message_content AS user_msg,
                   a.message_content AS summary,
                   a.generated_sql   AS sql
            FROM chat_conversations a
            JOIN chat_conversations u
              ON u.session_id = a.session_id
             AND u.email      = a.email
             AND u.id = (
                 SELECT MAX(id) FROM chat_conversations
                 WHERE email = a.email
                   AND session_id = a.session_id
                   AND role = 'user'
                   AND id < a.id
             )
            WHERE a.email      = ?
              AND a.session_id = ?
              AND a.role       = 'assistant'
            ORDER BY a.id DESC
            LIMIT ?
            """,
            (email, session_id, limit),
        ).fetchall()
        conn.close()
    except Exception as exc:
        print(f"[MemoryService] get_context_history failed: {exc}")
        return ""

    if not rows:
        return ""

    lines = []
    for row in reversed(rows):  # chronological order
        user_msg = row["user_msg"] or ""
        sql_val  = row["sql"]     or ""
        summary  = row["summary"] or ""
        lines.append(
            f"User asked: {user_msg} -> SQL built: {sql_val} -> Summary: {summary}"
        )
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Legacy in-memory service (backward-compatible with existing main.py callers)
# ---------------------------------------------------------------------------

class MemoryService:
    """
    In-memory session store kept for backward compatibility.

    All writes are also mirrored to query_sense.db via the new
    save_context_interaction() function so that the two storage layers
    stay in sync.
    """

    def __init__(self, max_history: int = 5, storage_path: str | None = None):
        self.sessions: dict[str, list[dict[str, Any]]] = {}
        self.max_history = max_history
        # storage_path is kept for API compatibility but no longer used
        self.storage_path = storage_path or os.path.join(
            os.getcwd(), ".querysense_memory.json"
        )
        self._load_from_db()

    # ── bootstrap: warm the in-memory dict from the DB on startup ──────────

    def _load_from_db(self) -> None:
        """Pre-populate the in-memory sessions dict from query_sense.db."""
        try:
            conn = _get_conn(self.storage_path)
            rows = conn.execute(
                "SELECT email, session_id, role, message_content, generated_sql "
                "FROM chat_conversations ORDER BY id ASC"
            ).fetchall()
            conn.close()
        except Exception:
            return

        for row in rows:
            email      = row["email"]      or "anonymous"
            session_id = row["session_id"] or "default"
            scope      = self._scope_key(session_id)
            if scope not in self.sessions:
                self.sessions[scope] = []
            entry: dict[str, Any] = {
                "role":    row["role"],
                "content": row["message_content"],
            }
            if row["generated_sql"]:
                # If the row is an assistant row with SQL, also add a synthetic
                # assistant_sql entry so build_history_context() can pick it up.
                if row["role"] == "assistant":
                    self.sessions[scope].append(entry)
                    self.sessions[scope].append(
                        {"role": "assistant_sql", "content": row["generated_sql"]}
                    )
                    continue
            self.sessions[scope].append(entry)

    # ── key helpers ─────────────────────────────────────────────────────────

    def _scope_key(
        self,
        session_id: str,
        api_key: str | None = None,
        connection_url: str | None = None,
    ) -> str:
        return session_id or "default"

    # ── legacy public methods ───────────────────────────────────────────────

    def get_context_augmented_prompt(
        self,
        session_id: str,
        user_prompt: str,
        api_key: str | None = None,
        connection_url: str | None = None,
    ) -> str:
        scope   = self._scope_key(session_id, api_key=api_key, connection_url=connection_url)
        history = self.sessions.get(scope, [])
        if not history:
            return user_prompt
        context_lines = [
            f"{msg.get('role', 'message')}: {msg.get('content', '')}"
            for msg in history
            if msg.get("content")
        ]
        context_str = "\n".join(context_lines)
        return f"Previous context:\n{context_str}\n\nNew user request: {user_prompt}"

    def build_history_context(
        self,
        session_id: str,
        api_key: str | None = None,
        connection_url: str | None = None,
    ) -> dict[str, Any]:
        scope       = self._scope_key(session_id, api_key=api_key, connection_url=connection_url)
        history     = self.sessions.get(scope, [])
        prior_turns = [
            {"role": entry.get("role", "message"), "content": entry.get("content", "")}
            for entry in history[-(self.max_history * 2):]
            if entry.get("content")
        ]
        last_table_name = None
        for entry in reversed(history):
            if entry.get("role") == "assistant_sql" and entry.get("content"):
                m = re.search(r"\bFROM\s+([a-zA-Z_][a-zA-Z0-9_]*)\b", entry["content"], re.IGNORECASE)
                if m and m.group(1).lower() not in ["sqlite_master", "sqlite_schema"]:
                    last_table_name = m.group(1)
                    break
        return {"prior_turns": prior_turns, "last_table_name": last_table_name}

    def save_interaction(
        self,
        session_id: str,
        user_prompt: str,
        assistant_message: str,
        generated_sql: str | None = None,
        api_key: str | None = None,
        connection_url: str | None = None,
    ) -> None:
        scope = self._scope_key(session_id, api_key=api_key, connection_url=connection_url)
        if scope not in self.sessions:
            self.sessions[scope] = []

        self.sessions[scope].append({"role": "user",      "content": user_prompt})
        self.sessions[scope].append({"role": "assistant",  "content": assistant_message})
        if generated_sql:
            self.sessions[scope].append({"role": "assistant_sql", "content": generated_sql})

        # Trim to max_history
        if len(self.sessions[scope]) > self.max_history * 2:
            self.sessions[scope] = self.sessions[scope][-(self.max_history * 2):]

        # Mirror to query_sense.db (use session_id as the session_key)
        save_context_interaction(
            session_key=session_id,
            user_prompt=user_prompt,
            sql=generated_sql or "",
            human_summary=assistant_message,
            storage_path=self.storage_path,
        )
