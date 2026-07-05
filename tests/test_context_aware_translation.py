import os
import tempfile
import unittest

from services.ai_translation_service import (
    RAG_CORE_SYSTEM_PROMPT,
    _looks_like_safe_select,
    _parse_translation_payload,
    resolve_grounding_context,
)
from services.planner_service import classify_response_mode
from services.rag_service import RAGService
from services.memory_service import MemoryService


class ContextAwareTranslationTests(unittest.TestCase):
    def setUp(self):
        self.schema_catalog = [
            {
                "name": "nkya",
                "columns": [{"name": "name", "type": "TEXT"}, {"name": "id", "type": "INTEGER"}],
            },
            {
                "name": "orders",
                "columns": [{"name": "order_id", "type": "INTEGER"}, {"name": "status", "type": "TEXT"}],
            },
        ]

    def test_resolves_alias_to_catalog_table(self):
        context = resolve_grounding_context(
            "show the table name",
            self.schema_catalog,
            history_context={"last_table_name": "nkya", "alias_mappings": {"nky": "nkya", "nikya": "nkya"}},
        )
        self.assertEqual(context["resolved_table"], "name")
        self.assertGreaterEqual(context["confidence"], 0.8)

    def test_falls_back_to_last_table_when_prompt_is_underspecified(self):
        context = resolve_grounding_context(
            "show all rows",
            self.schema_catalog,
            history_context={"last_table_name": "nkya", "alias_mappings": {}},
        )
        self.assertEqual(context["resolved_table"], "nkya")
        self.assertLess(context["confidence"], 1.0)

    def test_rejects_sql_that_targets_unknown_tables(self):
        self.assertFalse(_looks_like_safe_select("SELECT * FROM unknown_table", self.schema_catalog))

    def test_accepts_safe_select_against_catalog_table(self):
        self.assertTrue(_looks_like_safe_select("SELECT name FROM nkya", self.schema_catalog))

    def test_rag_system_prompt_contains_required_constraints(self):
        self.assertIn("Retrieved Database Schema Context", RAG_CORE_SYSTEM_PROMPT)
        self.assertIn("Zero Hallucination", RAG_CORE_SYSTEM_PROMPT)
        self.assertIn("LIMIT 50", RAG_CORE_SYSTEM_PROMPT)
        self.assertIn("render_manifest", RAG_CORE_SYSTEM_PROMPT)
        self.assertIn("Few-Shot Translation Layer", RAG_CORE_SYSTEM_PROMPT)
        self.assertIn("who buying most expensive stuff", RAG_CORE_SYSTEM_PROMPT)
        self.assertIn("make it a pie", RAG_CORE_SYSTEM_PROMPT)

    def test_rag_service_surfaces_relevant_schema_chunks(self):
        rag = RAGService(max_chunks=3)
        result = rag.retrieve(
            "show me the top customers by revenue",
            schema_catalog=self.schema_catalog,
            history_context={"last_table_name": "orders"},
        )
        self.assertGreater(len(result["chunks"]), 0)
        self.assertIn("orders", result["context_text"].lower())

    def test_rows_request_is_routed_to_data_retrieval(self):
        mode = classify_response_mode("show all rows of users table")
        self.assertEqual(mode, "data_retrieval")

    def test_parse_translation_payload_handles_fenced_json_with_context(self):
        payload = _parse_translation_payload(
            'Here is the best-fit answer:\n```json\n{"sql_query":"SELECT 1","render_manifest":{"visualization_type":"pie","x_axis":"name","y_axis":"count"},"human_summary":"A concise answer"}\n```',
            'show a pie chart of users',
            'SELECT 1',
        )
        self.assertEqual(payload["sql_query"], "SELECT 1")
        self.assertEqual(payload["render_manifest"]["visualization_type"], "pie")

    def test_memory_service_persists_history_per_scope(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            storage_path = os.path.join(temp_dir, "memory.json")
            service_a = MemoryService(storage_path=storage_path)
            service_a.save_interaction(
                "scope-1",
                "show me revenue",
                "I found the main trend",
                api_key="abc",
                connection_url="sqlite://demo",
            )

            service_b = MemoryService(storage_path=storage_path)
            prompt = service_b.get_context_augmented_prompt(
                "scope-1",
                "show the same but as a pie chart",
                api_key="abc",
                connection_url="sqlite://demo",
            )
            self.assertIn("show me revenue", prompt)


if __name__ == "__main__":
    unittest.main()
