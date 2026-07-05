from __future__ import annotations

from collections import OrderedDict
from copy import deepcopy
from dataclasses import dataclass
from difflib import SequenceMatcher
import re
import time
from typing import Any


@dataclass
class SemanticCacheEntry:
    prompt: str
    canonical_prompt: str
    schema_signature: str
    payload: dict[str, Any]
    created_at: float


class SemanticQueryCache:
    """In-memory semantic cache for similar natural-language prompts."""

    def __init__(self, max_entries: int = 64, ttl_seconds: int = 900, similarity_threshold: float = 0.76):
        self.max_entries = max_entries
        self.ttl_seconds = ttl_seconds
        self.similarity_threshold = similarity_threshold
        self._entries: OrderedDict[str, SemanticCacheEntry] = OrderedDict()

    def _canonicalize(self, prompt: str) -> str:
        text = prompt.lower().strip()
        replacements = {
            r"\bmost\s+expensive\b": "price_high",
            r"\bhighest\s+price\b": "price_high",
            r"\bpriciest\b": "price_high",
            r"\bcheapest\b": "price_low",
            r"\blowest\s+price\b": "price_low",
            r"\bmost\s+recent\b": "date_recent",
            r"\blatest\b": "date_recent",
            r"\bnewest\b": "date_recent",
            r"\bjoin\s+the\s+tables\b": "join",
            r"\bcombine\b": "join",
            r"\bmerged?\b": "join",
            r"\bchart(s)?\b": "chart",
            r"\bgraph(s)?\b": "chart",
            r"\bsell\s+the\s+most\b": "top_product",
            r"\bmost\s+sales\b": "top_product",
            r"\bmost\s+popular\b": "top_product",
            r"\bbest\b": "top_product",
        }
        for pattern, replacement in replacements.items():
            text = re.sub(pattern, replacement, text)
        tokens = re.findall(r"[a-z0-9_]+", text)
        stopwords = {
            "a", "an", "and", "are", "the", "of", "for", "from", "to", "my", "db",
            "database", "table", "tables", "show", "give", "please", "what", "which",
            "who", "whom", "is", "in", "on", "with", "that", "this", "it", "me",
        }
        filtered = [token for token in tokens if token not in stopwords]
        return " ".join(filtered)

    def _similarity(self, a: str, b: str) -> float:
        a_tokens = set(a.split())
        b_tokens = set(b.split())
        if not a_tokens or not b_tokens:
            return 0.0
        token_overlap = len(a_tokens & b_tokens) / len(a_tokens | b_tokens)
        ratio = SequenceMatcher(None, a, b).ratio()
        return (token_overlap * 0.65) + (ratio * 0.35)

    def _purge_expired(self) -> None:
        now = time.time()
        expired = [
            key
            for key, entry in self._entries.items()
            if now - entry.created_at > self.ttl_seconds
        ]
        for key in expired:
            self._entries.pop(key, None)

    def lookup(self, prompt: str, schema_signature: str = "") -> dict[str, Any] | None:
        self._purge_expired()
        canonical = self._canonicalize(prompt)
        best_key = None
        best_score = 0.0
        for key, entry in self._entries.items():
            if schema_signature and entry.schema_signature != schema_signature:
                continue
            score = self._similarity(canonical, entry.canonical_prompt)
            if score > best_score:
                best_score = score
                best_key = key
        if best_key is None or best_score < self.similarity_threshold:
            return None
        entry = self._entries[best_key]
        self._entries.move_to_end(best_key)
        payload = deepcopy(entry.payload)
        payload["cached"] = True
        payload["cache_similarity"] = round(best_score, 3)
        return payload

    def store(self, prompt: str, payload: dict[str, Any], schema_signature: str = "") -> None:
        self._purge_expired()
        canonical = self._canonicalize(prompt)
        key = f"{schema_signature}:{canonical}:{len(self._entries)}"
        self._entries[key] = SemanticCacheEntry(
            prompt=prompt,
            canonical_prompt=canonical,
            schema_signature=schema_signature,
            payload=deepcopy(payload),
            created_at=time.time(),
        )
        self._entries.move_to_end(key)
        while len(self._entries) > self.max_entries:
            self._entries.popitem(last=False)
