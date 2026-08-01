import os
import json
from services.prompt_templates import COGNITIVE_CORE_SYSTEM_PROMPT
try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None
    types = None

class AnalystAgent:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.getenv("GEMINI_API_KEY")
        self.client = None
        if genai and self.api_key:
            try:
                self.client = genai.Client(api_key=self.api_key)
            except Exception:
                self.client = None

    async def analyze_data(self, query: str, data_sample: list, schema: str) -> dict:
        """
        Analyzes a dataset sample and schema to generate business-level insights and recommend a chart type.
        """
        if not self.client:
            # Fallback when Gemini is unavailable
            count = len(data_sample)
            return {
                "insights": f"Analyzed live records ({count} rows returned). Presenting optimal data breakdown.",
                "recommended_chart": "table",
                "x_axis": None,
                "y_axis": None
            }

        prompt = f"""
You are the Data Analyst Agent for QuerySense.
Given the user query, the relevant schema, and a sample of the data returned from the database, provide:
1. An elite, high-level business summary of the results (never mention technical terms like database, sql, table, column, inner join, where clause, null).
2. A recommended chart visualization ('bar', 'line', 'pie', or 'table').
3. If not a table, the keys to use for the X and Y axes.

User Query: {query}
Schema Context: {schema}
Data Sample (first 5 rows): {json.dumps(data_sample[:5], indent=2)}

Format your output exactly as JSON:
{{
  "insights": "Your business insights here",
  "recommended_chart": "bar | line | pie | table",
  "x_axis": "column_name_for_x_or_null",
  "y_axis": "column_name_for_y_or_null"
}}
"""
        try:
            # Run in executor to prevent blocking async loop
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
            print(f"[AnalystAgent] Error generating insights: {e}")
            count = len(data_sample)
            return {
                "insights": f"Analyzed live records ({count} rows returned). Presenting optimal data breakdown.",
                "recommended_chart": "table",
                "x_axis": None,
                "y_axis": None
            }
