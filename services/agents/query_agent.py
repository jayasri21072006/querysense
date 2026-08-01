import os
import json
try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None
    types = None

class QueryAgent:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.client = None
        if genai and self.api_key:
            try:
                self.client = genai.Client(api_key=self.api_key)
            except Exception:
                self.client = None

    async def optimize_and_explain(self, sql: str, schema: str, explain_output: str = "") -> dict:
        """
        Analyzes the SQL query execution plan and database schema to optimize structure, clean up syntax, and suggest indexes.
        """
        if not self.client:
            return {
                "optimized_sql": sql,
                "suggestions": "No optimizations suggested. Standard SQL execution.",
                "indexes_recommended": []
            }

        prompt = f"""
You are the Query Agent for QuerySense.
Your role is to analyze a SQL query and its execution plan against the database schema to make sure it's optimized.
Suggest any structural index additions or cleaner query layouts.

Schema: {schema}
Query: {sql}
Explain Output: {explain_output}

Format your output exactly as JSON:
{{
  "optimized_sql": "Optimized SQL query (or original)",
  "suggestions": "Brief structural or optimization analysis",
  "indexes_recommended": ["CREATE INDEX ... on ...(...)"]
}}
"""
        try:
            import asyncio
            loop = asyncio.get_event_loop()

            def call_gemini():
                response = self.client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json"
                    )
                )
                return response.text

            res_text = await loop.run_in_executor(None, call_gemini)
            return json.loads(res_text)
        except Exception as e:
            print(f"[QueryAgent] Error: {e}")
            return {
                "optimized_sql": sql,
                "suggestions": f"Standard SQL execution. (Error: {e})",
                "indexes_recommended": []
            }
