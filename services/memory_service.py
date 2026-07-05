import json
import os
from typing import Any


class MemoryService:
    def __init__(self, max_history: int = 5, storage_path: str | None = None):
        self.sessions: dict[str, list[dict[str, Any]]] = {}
        self.max_history = max_history
        self.storage_path = storage_path or os.getenv("QUERYSENSE_MEMORY_PATH") or os.path.join(os.getcwd(), ".querysense_memory.json")
        self._load()

    def _load(self) -> None:
        if not os.path.exists(self.storage_path):
            return
        try:
            with open(self.storage_path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
                if isinstance(data, dict):
                    self.sessions = {k: list(v) for k, v in data.items() if isinstance(v, list)}
        except Exception:
            self.sessions = {}

    def _save(self) -> None:
        directory = os.path.dirname(self.storage_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        with open(self.storage_path, "w", encoding="utf-8") as handle:
            json.dump(self.sessions, handle, indent=2)

    def _scope_key(self, session_id: str, api_key: str | None = None, connection_url: str | None = None) -> str:
        parts = [session_id or "default"]
        if api_key:
            parts.append(api_key)
        if connection_url:
            parts.append(connection_url)
        return "::".join(parts)

    def get_context_augmented_prompt(
        self,
        session_id: str,
        user_prompt: str,
        api_key: str | None = None,
        connection_url: str | None = None,
    ) -> str:
        scope = self._scope_key(session_id, api_key=api_key, connection_url=connection_url)
        history = self.sessions.get(scope, [])
        if not history:
            return user_prompt

        context_lines = []
        for msg in history:
            role = msg.get("role", "message")
            content = msg.get("content", "")
            if content:
                context_lines.append(f"{role}: {content}")
        context_str = "\n".join(context_lines)
        return f"Previous context:\n{context_str}\n\nNew user request: {user_prompt}"

    def build_history_context(self, session_id: str, api_key: str | None = None, connection_url: str | None = None) -> dict[str, Any]:
        scope = self._scope_key(session_id, api_key=api_key, connection_url=connection_url)
        history = self.sessions.get(scope, [])
        prior_turns = []
        for entry in history[-self.max_history * 2:]:
            role = entry.get("role", "message")
            content = entry.get("content", "")
            if content:
                prior_turns.append({"role": role, "content": content})
        return {"prior_turns": prior_turns}

    def save_interaction(
        self,
        session_id: str,
        user_prompt: str,
        assistant_message: str,
        generated_sql: str | None = None,
        api_key: str | None = None,
        connection_url: str | None = None,
    ):
        scope = self._scope_key(session_id, api_key=api_key, connection_url=connection_url)
        if scope not in self.sessions:
            self.sessions[scope] = []

        self.sessions[scope].append({"role": "user", "content": user_prompt})
        self.sessions[scope].append({"role": "assistant", "content": assistant_message})
        if generated_sql:
            self.sessions[scope].append({"role": "assistant_sql", "content": generated_sql})

        if len(self.sessions[scope]) > self.max_history * 2:
            self.sessions[scope] = self.sessions[scope][-(self.max_history * 2):]
        self._save()
