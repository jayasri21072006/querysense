import re
from typing import Any


class RAGService:
    """Lightweight retrieval layer that builds a schema-focused RAG context."""

    def __init__(self, max_chunks: int = 5):
        self.max_chunks = max_chunks

    def _tokenize(self, text: str) -> set[str]:
        return {re.sub(r"[^a-z0-9]+", "", token.lower()) for token in re.findall(r"[a-zA-Z0-9_]+", text)}

    def _score_chunk(self, query_tokens: set[str], chunk_text: str) -> int:
        chunk_tokens = self._tokenize(chunk_text)
        overlap = len(query_tokens & chunk_tokens)
        score = overlap
        if "customer" in chunk_text.lower() and "customer" in query_tokens:
            score += 2
        if "order" in chunk_text.lower() and "order" in query_tokens:
            score += 2
        if "revenue" in chunk_text.lower() and "revenue" in query_tokens:
            score += 2
        return score

    def retrieve(self, user_prompt: str, schema_catalog: list[dict[str, Any]] | None = None, history_context: dict | None = None) -> dict[str, Any]:
        schema_catalog = schema_catalog or []
        history_context = history_context or {}
        
        # Pass the full schema for small databases (< 20 tables) to prevent over-filtering
        if len(schema_catalog) < 20:
            schema_blocks = []
            for table in schema_catalog:
                table_name = str(table.get("name", ""))
                columns = table.get("columns", [])
                col_desc = [f"{col.get('name')} {col.get('type') or 'TEXT'}" for col in columns]
                schema_blocks.append(f"Table '{table_name}': {', '.join(col_desc)}")
            
            relational_hints = """
Explicit Foreign Key Relationships:
- orders.user_id references users.id
- orders.product_id references products.id
"""
            context_text = "\n".join(schema_blocks) + "\n" + relational_hints
            return {
                "chunks": schema_blocks,
                "context_text": context_text,
                "used_history": False,
            }

        query_tokens = self._tokenize(user_prompt)
        chunks: list[tuple[int, str]] = []

        synonyms = {
            "best": "count",
            "popular": "count",
            "frequent": "count",
            "worst": "min",
            "stagnant": "min",
            "dead": "min",
            "who": "name",
            "where": "country",
            "when": "date",
            "trend": "date",
            "latest": "date",
        }
        expanded_tokens = set(query_tokens)
        for token, replacement in synonyms.items():
            if token in expanded_tokens:
                expanded_tokens.add(replacement)

        for table in schema_catalog:
            table_name = str(table.get("name", ""))
            columns = table.get("columns", [])
            column_names = ", ".join(str(col.get("name", "")) for col in columns)
            chunk_text = f"Table {table_name} columns: {column_names}"
            score = self._score_chunk(expanded_tokens, chunk_text)
            if score > 0:
                chunks.append((score, chunk_text))

        if history_context.get("last_table_name"):
            last_table = str(history_context["last_table_name"])
            chunks.append((4, f"Recent context referenced table {last_table}"))

        chunks.sort(key=lambda item: (-item[0], item[1]))
        selected = chunks[: self.max_chunks]
        context_text = "\n".join(chunk for _, chunk in selected) if selected else "No schema chunks matched the query."

        return {
            "chunks": [chunk for _, chunk in selected],
            "context_text": context_text,
            "used_history": bool(history_context.get("last_table_name")),
        }