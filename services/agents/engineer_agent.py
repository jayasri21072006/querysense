import os
import json
try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None
    types = None

class EngineerAgent:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.client = None
        if genai and self.api_key:
            try:
                self.client = genai.Client(api_key=self.api_key)
            except Exception:
                self.client = None

    async def optimize_query(self, sql: str, schema: str, explain_output: str = "") -> dict:
        """
        Analyzes a SQL query against the schema and optionally EXPLAIN output, suggesting improvements or indexes.
        """
        if not self.client:
            return {
                "optimized_sql": sql,
                "suggestions": "No optimizations suggested. Standard SQL execution.",
                "indexes_recommended": []
            }

        prompt = f"""
You are the Data Engineer Agent for QuerySense.
Analyze this SQL query against the database schema. If provided, also check the EXPLAIN query plan output.
Identify any performance improvements, suggest indexes, or clean up the SQL query if it uses sub-optimal syntax.

Database Schema: {schema}
SQL Query: {sql}
EXPLAIN Query Plan: {explain_output}

Format your output exactly as JSON:
{{
  "optimized_sql": "Your optimized single-line SQL query here (or the original if already optimal)",
  "suggestions": "Brief explanation of suggestions or findings",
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
            print(f"[EngineerAgent] Error optimizing query: {e}")
            return {
                "optimized_sql": sql,
                "suggestions": f"Standard SQL execution. (Error: {e})",
                "indexes_recommended": []
            }
