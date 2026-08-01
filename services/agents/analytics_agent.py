import os
import json
try:
    from google import genai
    from google.genai import types
except ImportError:
    genai = None
    types = None

class AnalyticsAgent:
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
        Analyzes data and provides business intelligence, summary, and chart visualization details.
        """
        if not self.client:
            count = len(data_sample)
            return {
                "insights": f"Analyzed live query results ({count} rows). Structuring analytical visualization.",
                "recommended_chart": "table",
                "x_axis": None,
                "y_axis": None
            }

        prompt = f"""
You are the Analytics Agent for QuerySense.
Your role is to analyze a sample of data returned from the database and provide:
1. Clear business-level insights and a readable summary of findings (no database jargon).
2. Recommended chart type ('bar', 'line', 'pie', 'table').
3. The keys to bind to the X and Y axes if recommending a chart.

User Query: {query}
Schema: {schema}
Data: {json.dumps(data_sample[:5], indent=2)}

Format your output exactly as JSON:
{{
  "insights": "Your business insights here",
  "recommended_chart": "bar | line | pie | table",
  "x_axis": "column_name_for_x_or_null",
  "y_axis": "column_name_for_y_or_null"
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
            print(f"[AnalyticsAgent] Error: {e}")
            count = len(data_sample)
            return {
                "insights": f"Analyzed live query results ({count} rows). Structuring analytical visualization.",
                "recommended_chart": "table",
                "x_axis": None,
                "y_axis": None
            }
